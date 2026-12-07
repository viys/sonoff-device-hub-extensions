"""Register the three versioned ZBL operations after reviewed panel activation."""

from asyncio import Lock
from dataclasses import dataclass
import logging
import re

import probatio
from homeassistant.components import websocket_api
from homeassistant.components.zha.const import DATA_ZHA
from homeassistant.components.zha.helpers import async_get_zha_device_proxy
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from zigpy.device import ZigbeeDevice

from .controller import ZblScheduleController
from .schedule import DeviceSchedule
from .wire import ScheduleError
from .zha_transport import ZblZhaTransport


COMMAND_SCOPE = "zbl_schedule"
_PREFIX = f"sonoff_device_hub/{COMMAND_SCOPE}"
_STANDALONE_PREFIX = "sonoff_zbl_schedule"
_LOGGER = logging.getLogger(__name__)
_DEVICE_ID = probatio.All(str, probatio.Match(r"^[a-zA-Z0-9_-]{1,64}\Z"))
_TOKEN = probatio.All(str, probatio.Match(r"^[0-9a-f]{32}\Z"))
_PANEL_ERRORS = frozenset({
    "activation_confirmation_required", "activation_not_verified", "active_group_changed",
    "conflicting_reply", "device_unavailable", "incompatible_device", "incomplete_week",
    "invalid_approval", "invalid_group", "invalid_schedule", "invalid_snapshot",
    "schedule_changed", "schedule_timeout", "too_many_sessions", "unexpected_reply",
    "unsupported_firmware", "unsupported_schedule_mode", "write_rejected",
})


@callback
def _zha_device(hass: HomeAssistant, identifier: str) -> ZigbeeDevice:
    """Resolve one enrolled, enabled device on the current ZHA config entry."""
    data = hass.data.get(DATA_ZHA)
    entry = dr.async_get(hass).async_get(identifier)
    if (
        data is None or data.gateway_proxy is None or entry is None
        or entry.entry_type is dr.DeviceEntryType.SERVICE or entry.disabled_by is not None
        or data.gateway_proxy.config_entry.entry_id not in entry.config_entries
        or not any(domain == "zha" for domain, _ in entry.identifiers)
        or not any(kind == dr.CONNECTION_ZIGBEE for kind, _ in entry.connections)
    ):
        raise ScheduleError("device_unavailable")
    try:
        device = async_get_zha_device_proxy(hass, identifier).device.device
    except (AttributeError, KeyError, StopIteration, ValueError):
        raise ScheduleError("device_unavailable") from None
    if not isinstance(device, ZigbeeDevice):
        raise ScheduleError("incompatible_device")
    return device


@dataclass(frozen=True)
class _Binding:
    """Keep all administrators on one schedule lock for a native device."""

    device: ZigbeeDevice
    controller: ZblScheduleController


class ZblPanelRuntime:
    """Keep only entry-owned device references and revoke them on unload."""

    def __init__(self, hass: HomeAssistant, device_id: str, runtime_key: str) -> None:
        """Create the one device binding for an explicitly activated panel."""
        self.hass = hass
        self._runtime_key = runtime_key
        self._device_id = device_id
        self._binding: _Binding | None = None
        self._lock = Lock()
        self._closed = False

    async def async_controller(self, identifier: str, *, create: bool) -> ZblScheduleController:
        """Resolve the current device before any read, preview or confirmation."""
        async with self._lock:
            if self._closed or identifier != self._device_id:
                raise ScheduleError("device_unavailable")
            device = _zha_device(self.hass, identifier)
            previous = self._binding
            if previous is not None:
                if previous.device is device:
                    return previous.controller
                self._binding = None
                await previous.controller.async_close()
            if not create or _zha_device(self.hass, identifier) is not device:
                raise ScheduleError("invalid_snapshot")
            controller = ZblScheduleController(DeviceSchedule(ZblZhaTransport(device)))
            self._binding = _Binding(device, controller)
            return controller

    async def async_close(self) -> None:
        """Detach the endpoint handlers from this runtime and drain confirmed writes."""
        async with self._lock:
            self._closed = True
            # Keep the registration occupied until the old device locks are drained.
            if self._binding is not None:
                await self._binding.controller.async_close()
                self._binding = None
            if self.hass.data.get(self._runtime_key) is self:
                self.hass.data.pop(self._runtime_key)


@callback
def register_zbl_panel(hass: HomeAssistant, device_id: str, *, standalone: bool = False) -> ZblPanelRuntime:
    """Register the fixed API under the independent entry or the historical C4 host."""
    prefix = _STANDALONE_PREFIX if standalone else _PREFIX
    registered_key = f"{prefix}/registered"
    if prefix in hass.data:
        raise ScheduleError("device_unavailable")
    if not isinstance(device_id, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", device_id):
        raise ScheduleError("incompatible_device")
    runtime = ZblPanelRuntime(hass, device_id, prefix)
    if registered_key not in hass.data:
        schemas = {
            f"{prefix}/read": {"group": int},
            f"{prefix}/prepare": {"snapshot_id": _TOKEN, "week": list},
            f"{prefix}/approve": {"approval_id": _TOKEN, "activate": bool},
        }
        validators = {
            command: probatio.Schema({"type": command, "id": int, "device_id": _DEVICE_ID, **fields}, required=True)
            for command, fields in schemas.items()
        }

        async def dispatch(host, connection, raw) -> None:
            """Map native admin callers to typed operations and sanitize errors."""
            try:
                msg = validators[raw["type"]](raw)
            except probatio.Invalid:
                connection.send_error(raw["id"], "invalid_format", "Invalid ZBL schedule request")
                return
            active = host.data.get(prefix)
            if active is None:
                connection.send_error(msg["id"], "device_unavailable", "ZBL panel is unavailable")
                return
            action = msg["type"].rsplit("/", 1)[1]
            owner = connection.user.id
            try:
                controller = await active.async_controller(msg["device_id"], create=action == "read")
                if action == "read":
                    result = await controller.async_read(owner, msg["group"])
                elif action == "prepare":
                    result = controller.prepare(owner, msg["snapshot_id"], msg["week"])
                else:
                    result = await controller.async_approve(owner, msg["approval_id"], activate=msg["activate"])
            except ScheduleError as error:
                reason = str(error)
                code = reason if reason in _PANEL_ERRORS else "unexpected_reply"
                _LOGGER.debug("ZBL schedule %s failed (%s)", action, code)
                connection.send_error(msg["id"], code, "ZBL schedule operation did not complete")
                return
            if active._closed or host.data.get(prefix) is not active:
                connection.send_error(msg["id"], "device_unavailable", "ZBL panel is unavailable")
            else:
                connection.send_result(msg["id"], result)

        for command in schemas:
            envelope = probatio.All(probatio.Schema({"type": command}, extra=probatio.ALLOW_EXTRA))
            handler = websocket_api.require_admin(websocket_api.async_response(dispatch))
            websocket_api.async_register_command(hass, websocket_api.websocket_command(envelope)(handler))
        hass.data[registered_key] = True
    hass.data[prefix] = runtime
    return runtime
