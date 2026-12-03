"""Exercise the real Zigpy endpoint and request framing without a coordinator."""

import asyncio
from contextvars import ContextVar
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.exceptions import Unauthorized
from zigpy.device import ZigbeeDevice
from zigpy.endpoint import Status
from zigpy.types import EUI64, NWK, PacketPriority, SerializableBytes, ZigbeePacket, uint8_t
from zigpy.util import ListenableMixin
from zigpy.zcl import foundation as zcl
from zigpy.zcl.clusters.general import Ota

from extensions.sonoff_zbl_schedule.controller import ZblScheduleController
from extensions.sonoff_zbl_schedule import ha_panel
from extensions.sonoff_zbl_schedule.ha_panel import register_zbl_panel
from extensions.sonoff_zbl_schedule.schedule import DeviceSchedule
from extensions.sonoff_zbl_schedule.wire import ScheduleError, Transition, read_day, read_request, write_request
from extensions.sonoff_zbl_schedule.zha_transport import ZblZhaTransport


BASE = ((Transition(0, 1600),),) * 7
ATTR = 0x601D
CLUSTER = 0xFC11
PRIVATE = 0x13


class TransportTests(unittest.IsolatedAsyncioTestCase):
    """Use Zigpy's native serializers and device request machinery with a fake radio."""

    async def asyncSetUp(self):
        """Configure one synthetic ZBL on the exact inspected firmware."""
        self.listener = ListenableMixin()
        self.listener._listeners = {}
        self.radio = Mock()
        self.radio._packet_priority_var = ContextVar("test_packet_priority", default=PacketPriority.NORMAL)
        self.radio.add_listener.side_effect = self.listener.add_listener
        self.radio.remove_listener.side_effect = self.listener.remove_listener
        self.radio.request = AsyncMock(side_effect=self.send)
        self.device = ZigbeeDevice(self.radio, EUI64.convert("00:00:00:00:00:00:00:01"), NWK(0x1234))
        self.device.model = "TRV-ZBL"
        self.device.manufacturer = "SONOFF"
        self.device.node_desc = SimpleNamespace(is_end_device=False)
        endpoint = self.device.add_endpoint(1)
        endpoint.profile_id = 0x0104
        endpoint.status = Status.ZDO_INIT
        endpoint.add_input_cluster(CLUSTER)
        self.ota = endpoint.add_output_cluster(Ota.cluster_id)
        self.ota._update_attribute(Ota.AttributeDefs.current_file_version.id, 0x00001006)
        self.radio.devices = {self.device.ieee: self.device}
        self.active = 0
        self.weeks = [list(BASE) for _ in range(3)]
        self.mutations = []
        self.mode = "normal"
        self.transport = ZblZhaTransport(self.device)

    def emit(self, packet, **overrides):
        """Feed the same raw listener interface as ControllerApplication.packet_received."""
        fields = {"sender": self.device, "profile": 0x0104, "cluster": CLUSTER,
                  "source_endpoint": 1, "target_endpoint": 1}
        fields.update(overrides)
        self.listener.listener_event("handle_message", *fields.values(), packet)

    async def send(self, **request):
        """Return encoded APS replies to the Zigpy listener or native one-reply matcher."""
        header, body = zcl.ZCLHeader.deserialize(request["data"])
        self.assertEqual((request["device"], request["cluster"], request["src_ep"], request["dst_ep"]),
                         (self.device, CLUSTER, 1, 1))
        self.assertFalse(request["force_route_discovery"])
        self.assertIsNone(header.manufacturer)
        if header.frame_control.frame_type == zcl.FrameType.GLOBAL_COMMAND:
            if header.command_id == zcl.GeneralCommand.Read_Attributes:
                self.assertEqual(body, b"\x1d\x60")
                command = zcl.GeneralCommand.Read_Attributes_rsp
                record = zcl.ReadAttributeRecord(attrid=ATTR, status=zcl.Status.SUCCESS,
                                                 value=zcl.TypeValue(zcl.DataTypeId.uint8, uint8_t(self.active)))
            else:
                self.assertEqual(header.command_id, zcl.GeneralCommand.Write_Attributes)
                self.assertEqual(body[:3], b"\x1d\x60\x20")
                self.active = body[3]
                self.mutations.append(("activate", self.active))
                command = zcl.GeneralCommand.Write_Attributes_rsp
                record = zcl.WriteAttributesStatusRecord(status=zcl.Status.SUCCESS)
            reply = zcl.ZCLHeader.general(header.tsn, command, direction=zcl.Direction.Server_to_Client)
            encoded = zcl.GENERAL_COMMANDS[command].schema(status_records=[record]).serialize()
            self.device.packet_received(ZigbeePacket(profile_id=0x0104, cluster_id=CLUSTER, src_ep=1, dst_ep=1,
                                                      data=SerializableBytes(reply.serialize() + encoded)))
            return None
        self.assertEqual(header.command_id, PRIVATE)
        self.assertFalse(request["expect_reply"])
        self.assertTrue(header.frame_control.disable_default_response)
        reply = zcl.ZCLHeader.cluster(header.tsn, PRIVATE, direction=zcl.Direction.Server_to_Client).serialize()
        operation, group = body[1:3]
        if self.mode == "silent":
            return None
        if operation == 1:
            mask = body[4]
            _, points = read_day(group, b"\x01\x00" + body[2:4] + b"\x01" + body[5:])
            self.assertEqual(group, self.active)
            for day in range(7):
                if mask & (1 << day):
                    self.weeks[group][day] = points
            self.mutations.append(("write", mask))
            self.emit(reply + body[:3] + b"\x00")
            return None
        for day, points in reversed(tuple(enumerate(self.weeks[group]))):
            sample = write_request(group, 1 << day, points)
            frame = sample[:1] + b"\x00" + sample[2:]
            # An invalid frame with any wrong correlation key must be ignored.
            invalid = reply + frame[:3] + b"\xff"
            self.emit(invalid, sender=object())
            self.emit(invalid, profile=0xC05E)
            self.emit(invalid, cluster=0xFC12)
            self.emit(invalid, source_endpoint=2)
            self.emit(invalid, target_endpoint=2)
            self.emit(reply[:1] + bytes(((header.tsn + 1) % 256,)) + invalid[2:])
            self.emit(reply + frame[:2] + bytes(((group + 1) % 3,)) + b"\xff")
            self.emit(reply + frame)
            if self.mode == "conflict":
                self.emit(reply + frame[:-2] + (1700).to_bytes(2, "little"))
                return None
        return None

    async def test_real_framing_consent_and_read_back(self):
        """Run the existing save operation through native Zigpy framing and correlation."""
        schedule = DeviceSchedule(self.transport)
        original = await schedule.read(2)
        self.assertEqual(original.week, BASE)
        self.assertEqual(self.mutations, [])
        edited = ((Transition(0, 1700),),) + BASE[1:]
        with self.assertRaisesRegex(ScheduleError, "^activation_confirmation_required$"):
            await schedule.save(original, edited, allow_activation=False)
        applied = await schedule.save(original, edited, allow_activation=True)
        self.assertEqual(applied.state, "verified")
        self.assertEqual(self.mutations, [("activate", 2), ("write", 1)])
        self.assertEqual(self.listener._listeners, {})

    async def test_cancellation_timeout_and_conflicting_reply(self):
        """Discard each listener and never retransmit after an incomplete write or read."""
        self.mode = "conflict"
        with self.assertRaisesRegex(ScheduleError, "^conflicting_reply$"):
            await self.transport.week_response(read_request(0))
        self.assertEqual(self.listener._listeners, {})
        self.mode = "silent"
        previous = self.radio.request.await_count
        with patch("extensions.sonoff_zbl_schedule.zha_transport._REPLY_TIMEOUT", 0.02):
            with self.assertRaises(TimeoutError):
                await self.transport.write_day(write_request(0, 1, BASE[0]))
        self.assertEqual(self.radio.request.await_count, previous + 1)
        self.assertEqual(self.listener._listeners, {})
        operation = asyncio.create_task(self.transport.week_response(read_request(0)))
        while not self.listener._listeners:
            await asyncio.sleep(0)
        operation.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await operation
        self.assertEqual(self.listener._listeners, {})

    async def test_wrong_firmware_and_replaced_device(self):
        """Reject a changed fingerprint before any Zigbee packet is sent."""
        self.device.ota_in_progress = True
        with self.assertRaisesRegex(ScheduleError, "^device_unavailable$"):
            await self.transport.active_group()
        self.device.ota_in_progress = False
        self.ota._update_attribute(Ota.AttributeDefs.current_file_version.id, 0x00001007)
        with self.assertRaisesRegex(ScheduleError, "^unsupported_firmware$"):
            await self.transport.active_group()
        self.radio.devices[self.device.ieee] = object()
        with self.assertRaisesRegex(ScheduleError, "^device_unavailable$"):
            await self.transport.week_response(read_request(0))
        self.radio.request.assert_not_awaited()

    async def test_panel_confirmation_binds_owner_snapshot_and_exact_draft(self):
        """Exercise the versioned panel operation through the native framed transport."""
        panel = ZblScheduleController(DeviceSchedule(self.transport))
        baseline = await panel.async_read("admin", 2)
        self.assertEqual(baseline["api"], 1)
        draft = baseline["week"]
        draft[0] = [[0, 1700]]
        with self.assertRaisesRegex(ScheduleError, "^invalid_snapshot$"):
            panel.prepare("other", baseline["snapshot_id"], draft)
        with self.assertRaisesRegex(ScheduleError, "^invalid_schedule$"):
            panel.prepare("admin", baseline["snapshot_id"], [[[True, 1600]]] * 7)
        plan = panel.prepare("admin", baseline["snapshot_id"], draft)
        self.assertEqual(plan["changed_days"], [0])
        self.assertTrue(plan["requires_activation"])
        self.assertEqual(self.mutations, [])
        draft[0][0][1] = 1900
        with self.assertRaisesRegex(ScheduleError, "^invalid_approval$"):
            await panel.async_approve("other", plan["approval_id"], activate=True)
        with self.assertRaisesRegex(ScheduleError, "^activation_confirmation_required$"):
            await panel.async_approve("admin", plan["approval_id"], activate=False)
        result = await panel.async_approve("admin", plan["approval_id"], activate=True)
        self.assertEqual(result["state"], "verified")
        self.assertEqual(self.weeks[2][0], (Transition(0, 1700),))
        with self.assertRaisesRegex(ScheduleError, "^invalid_approval$"):
            await panel.async_approve("admin", plan["approval_id"], activate=True)
        self.assertEqual(self.mutations, [("activate", 2), ("write", 1)])
        await panel.async_close()
        with self.assertRaisesRegex(ScheduleError, "^device_unavailable$"):
            await panel.async_read("admin", 2)

    async def test_expiry_and_fresh_read_revoke_previous_confirmation(self):
        """Ensure stale or superseded UI approvals cannot write anything."""
        panel = ZblScheduleController(DeviceSchedule(self.transport))
        with patch("extensions.sonoff_zbl_schedule.controller.monotonic", return_value=100):
            baseline = await panel.async_read("admin", 2)
            draft = baseline["week"]
            draft[0] = [[0, 1700]]
            plan = panel.prepare("admin", baseline["snapshot_id"], draft)
        with patch("extensions.sonoff_zbl_schedule.controller.monotonic", return_value=220):
            with self.assertRaisesRegex(ScheduleError, "^invalid_approval$"):
                await panel.async_approve("admin", plan["approval_id"], activate=True)
            plan = panel.prepare("admin", baseline["snapshot_id"], draft)
            await panel.async_read("admin", 1)
            with self.assertRaisesRegex(ScheduleError, "^invalid_approval$"):
                await panel.async_approve("admin", plan["approval_id"], activate=True)
            with self.assertRaisesRegex(ScheduleError, "^invalid_snapshot$"):
                panel.prepare("admin", baseline["snapshot_id"], draft)
        self.assertEqual(self.mutations, [])

    async def test_native_ha_admin_api_and_unload(self):
        """Exercise the real registered authorization wrapper and typed operations."""
        pending = []

        def background(coro, name, *, eager_start):
            """Run the native websocket request task on the test event loop."""
            task = asyncio.create_task(coro, name=name)
            pending.append(task)
            return task

        entry = SimpleNamespace(entry_type=None, disabled_by=None, config_entries={"gateway"},
                                identifiers={("zha", "fixture")}, connections={(ha_panel.dr.CONNECTION_ZIGBEE, "fixture")})
        registry = SimpleNamespace(async_get=Mock(return_value=entry))
        gateway = SimpleNamespace(config_entry=SimpleNamespace(entry_id="gateway"))
        hass = SimpleNamespace(data={ha_panel.DATA_ZHA: SimpleNamespace(gateway_proxy=gateway)},
                               async_create_background_task=background)
        runtime = register_zbl_panel(hass, "valve")
        commands = hass.data["websocket_api"]
        self.assertEqual(len(commands), 3)
        connection = Mock()
        connection.user = SimpleNamespace(id="admin", is_admin=True)

        async def call(name, **fields):
            """Pass a message through the native registered envelope and wrapper."""
            command = "sonoff_device_hub/zbl_schedule/" + name
            handler, envelope = commands[command]
            handler(hass, connection, envelope({"id": 1, "type": command, "device_id": "valve", **fields}))
            await pending.pop()
            connection.async_handle_exception.assert_not_called()

        # Keep access checks in front of the real resolver and native proxy shape.
        with (
            patch.object(ha_panel.dr, "async_get", return_value=registry),
            patch.object(ha_panel, "async_get_zha_device_proxy",
                         return_value=SimpleNamespace(device=SimpleNamespace(device=self.device))) as resolve,
        ):
            connection.user.is_admin = False
            with self.assertRaises(Unauthorized):
                await call("read", group=2)
            resolve.assert_not_called()
            self.radio.request.assert_not_awaited()
            connection.user.is_admin = True
            await call("read", group=2, device_id="different-valve")
            self.assertEqual(connection.send_error.call_args.args[1], "device_unavailable")
            resolve.assert_not_called()
            connection.send_error.reset_mock()
            await call("read", group=2, cluster=0xFC11)
            connection.send_error.assert_called_once_with(1, "invalid_format", "Invalid ZBL schedule request")
            self.radio.request.assert_not_awaited()
            await call("read", group=2)
            original = connection.send_result.call_args.args[1]
            draft = original["week"]
            draft[0] = [[0, 1750]]
            await call("prepare", snapshot_id=original["snapshot_id"], week=draft)
            plan = connection.send_result.call_args.args[1]
            await call("approve", approval_id=plan["approval_id"], activate=True)
            self.assertEqual(connection.send_result.call_args.args[1]["state"], "verified")
            self.assertEqual(self.mutations, [("activate", 2), ("write", 1)])
            await runtime.async_close()
            request_count = self.radio.request.await_count
            await call("read", group=2)
            self.assertEqual(connection.send_error.call_args.args[1], "device_unavailable")
            self.assertEqual(self.radio.request.await_count, request_count)
            replacement = register_zbl_panel(hass, "valve")
            self.assertEqual(len(commands), 3)
            await replacement.async_close()
