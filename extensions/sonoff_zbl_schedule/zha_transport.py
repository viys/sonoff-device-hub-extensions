"""Native Zigpy transport for the inspected SONOFF TRV-ZBL firmware."""

from asyncio import Future, Lock, get_running_loop, timeout

from zigpy.device import ZigbeeDevice
from zigpy.endpoint import Status as EndpointStatus
from zigpy.exceptions import ZigbeeException
from zigpy.types import uint8_t
from zigpy.zcl import foundation as zcl
from zigpy.zcl.clusters.general import Ota

from .wire import DAYS, ScheduleError, read_day, read_request, write_request


_MODEL = "TRV-ZBL"
_FIRMWARE = 0x00001006
_PROFILE = 0x0104
_CLUSTER = 0xFC11
_COMMAND = 0x13
_ACTIVE_GROUP = 0x601D
_MAX_REPLY_BYTES = 6 + 12 * 4
_REPLY_TIMEOUT = 15


class _ScheduleReplies:
    """Collect replies for a single device, endpoint, TSN and group."""

    def __init__(self, device: ZigbeeDevice, endpoint: int, tsn: int, operation: int, group: int) -> None:
        """Register correlation state before the request can leave the coordinator."""
        self.device = device
        self.endpoint = endpoint
        self.tsn = tsn
        self.operation = operation
        self.group = group
        self.days = {}
        self.result: Future[tuple[bytes, ...] | ScheduleError] = get_running_loop().create_future()

    def handle_message(self, sender, profile, cluster, source_endpoint, target_endpoint, data) -> None:
        """Observe raw application frames before unknown cluster commands are deserialized."""
        if (
            self.result.done() or sender is not self.device or profile != _PROFILE or cluster != _CLUSTER
            or source_endpoint != self.endpoint or target_endpoint != self.endpoint
            or not 3 <= len(data) <= _MAX_REPLY_BYTES + 3
        ):
            return
        try:
            header, body = zcl.ZCLHeader.deserialize(data)
        except ValueError:
            return
        if (
            header.tsn != self.tsn or header.command_id != _COMMAND or header.manufacturer is not None
            or header.frame_control.frame_type != zcl.FrameType.CLUSTER_COMMAND
            or header.direction != zcl.Direction.Server_to_Client or body[:3] != bytes((1, self.operation, self.group))
        ):
            return
        if self.operation == 1:
            # DeviceSchedule checks the status and then issues a separate read-back.
            self.result.set_result((body,))
            return
        try:
            day, points = read_day(self.group, body)
            previous = self.days.get(day)
            if previous is not None and previous[0] != points:
                raise ScheduleError("conflicting_reply")
            self.days[day] = points, body
        except ScheduleError as error:
            self.result.set_result(error)
            return
        if len(self.days) == DAYS:
            self.result.set_result(tuple(self.days[day][1] for day in range(DAYS)))


class ZblZhaTransport:
    """Bind schedule operations to an initialized valve on the current controller."""

    def __init__(self, device: ZigbeeDevice) -> None:
        """Capture the fixed vendor cluster without modifying any quirk or device."""
        endpoint = device.endpoints.get(1) if isinstance(device, ZigbeeDevice) else None
        if endpoint is None or endpoint.profile_id != _PROFILE or _CLUSTER not in endpoint.in_clusters:
            raise ScheduleError("incompatible_device")
        self._device = device
        self._endpoint = endpoint
        self._cluster = endpoint.in_clusters[_CLUSTER]
        self._requests = Lock()
        self._check_device()

    def _check_device(self) -> None:
        """Refuse removed, replaced or unverified devices before sending anything."""
        device = self._device
        if device.manufacturer != "SONOFF" or device.model != _MODEL:
            raise ScheduleError("incompatible_device")
        if (
            device.application.devices.get(device.ieee) is not device or not device.is_initialized
            or device.ota_in_progress or self._endpoint.status != EndpointStatus.ZDO_INIT
            or device.endpoints.get(self._endpoint.endpoint_id) is not self._endpoint
            or self._endpoint.in_clusters.get(_CLUSTER) is not self._cluster
        ):
            raise ScheduleError("device_unavailable")
        versions = {
            ota.get(Ota.AttributeDefs.current_file_version.id)
            for endpoint_id, endpoint in device.endpoints.items() if endpoint_id
            if (ota := endpoint.out_clusters.get(Ota.cluster_id)) is not None
        }
        if versions != {_FIRMWARE}:
            raise ScheduleError("unsupported_firmware")

    async def _attributes(self, command, arguments):
        """Send one native global attribute request with no application retry."""
        self._check_device()
        try:
            return await self._cluster.request(True, command, zcl.GENERAL_COMMANDS[command].schema,
                                               arguments, retries=0, manufacturer=None)
        except ZigbeeException:
            raise ScheduleError("device_unavailable") from None

    async def active_group(self) -> int:
        """Read the valve's active group over Zigbee, bypassing cached attributes."""
        async with self._requests:
            response = await self._attributes(zcl.GeneralCommand.Read_Attributes, [_ACTIVE_GROUP])
            records = getattr(response, "status_records", ())
            if len(records) != 1 or records[0].attrid != _ACTIVE_GROUP or records[0].status != zcl.Status.SUCCESS:
                raise ScheduleError("unexpected_reply")
            value = records[0].value
            if value is None or value.type != zcl.DataTypeId.uint8 or not isinstance(value.value, uint8_t):
                raise ScheduleError("unexpected_reply")
            group = int(value.value)
            read_request(group)
            self._check_device()
            return group

    async def activate(self, group: int) -> None:
        """Write only the explicitly approved active group and check its response."""
        read_request(group)
        value = zcl.Attribute(attrid=_ACTIVE_GROUP, value=zcl.TypeValue(zcl.DataTypeId.uint8, uint8_t(group)))
        async with self._requests:
            response = await self._attributes(zcl.GeneralCommand.Write_Attributes, [value])
            records = getattr(response, "status_records", ())
            if len(records) != 1 or records[0].status != zcl.Status.SUCCESS:
                raise ScheduleError("write_rejected")
            self._check_device()

    async def week_response(self, command: bytes) -> tuple[bytes, ...]:
        """Collect all seven days from the selected device's one read request."""
        if len(command) != 3 or command != read_request(command[2]):
            raise ScheduleError("invalid_group")
        return await self._exchange(command)

    async def write_day(self, command: bytes) -> bytes:
        """Accept only canonical heating payloads and return the bound status reply."""
        if len(command) < 6 or command[:2] != b"\x01\x01":
            raise ScheduleError("invalid_schedule")
        group, mask = command[2], command[4]
        _, points = read_day(group, b"\x01\x00" + command[2:4] + b"\x01" + command[5:])
        if command != write_request(group, mask, points):
            raise ScheduleError("invalid_schedule")
        return (await self._exchange(command))[0]

    async def _exchange(self, command: bytes) -> tuple[bytes, ...]:
        """Subscribe before sending and leave no listener behind after timeout or cancel."""
        async with self._requests:
            self._check_device()
            device, endpoint = self._device, self._endpoint
            application = device.application
            tsn = device.get_sequence()
            header = zcl.ZCLHeader.cluster(tsn, _COMMAND)
            header.frame_control = header.frame_control.replace(disable_default_response=True)
            replies = _ScheduleReplies(device, endpoint.endpoint_id, tsn, command[1], command[2])
            application.add_listener(replies)
            try:
                async with timeout(_REPLY_TIMEOUT):
                    # Zigpy's one-reply future would consume only the first day.
                    await endpoint.request(cluster=_CLUSTER, sequence=tsn, data=header.serialize() + command,
                                           command_id=_COMMAND, expect_reply=False, ask_for_ack=True, retries=0)
                    result = await replies.result
            except ZigbeeException:
                raise ScheduleError("device_unavailable") from None
            finally:
                application.remove_listener(replies)
                replies.result.cancel()
            if isinstance(result, ScheduleError):
                raise result
            self._check_device()
            return result
