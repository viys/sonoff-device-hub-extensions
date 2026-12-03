"""Mount independently reviewed ZBL assets in the native HA frontend."""

from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest
from pathlib import Path
import re
from typing import ClassVar

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .ha_panel import COMMAND_SCOPE, ZblPanelRuntime, register_zbl_panel
from .wire import ScheduleError


_PANEL = "sonoff-device-hub-zbl"
_KEY = f"{_PANEL}/mount"
_VIEW = f"{_PANEL}/view"
_FILES = ("mount.js", "panel.js")
_LIMIT = 128 * 1024
_ASSET_ROUTE = "/api/sonoff_device_hub/device-panel"


def _checked_assets(expected: dict[str, str], verified_files: dict[str, bytes] | None) -> tuple[str, dict[str, bytes]]:
    """Read the fixed local modules and match the separate host's reviewed digests."""
    if set(expected) != set(_FILES) or any(
        not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value) for value in expected.values()
    ):
        raise ScheduleError("unverified_panel")
    if verified_files is not None and set(verified_files) != set(_FILES):
        raise ScheduleError("unverified_panel")
    scripts = {}
    for name in _FILES:
        try:
            if verified_files is None:
                with Path(__file__).with_name(name).open("rb") as stream:
                    source = stream.read(_LIMIT + 1)
            else:
                source = verified_files[name]
        except OSError:
            raise ScheduleError("unverified_panel") from None
        if not 1 <= len(source) <= _LIMIT or not compare_digest(sha256(source).hexdigest(), expected[name]):
            raise ScheduleError("unverified_panel")
        scripts[name] = source
    key = sha256(bytes.fromhex("".join(expected[name] for name in _FILES))).hexdigest()
    return key, scripts


class _PanelAssets(HomeAssistantView):
    """Serve the fixed JavaScript bytes without exposing configuration or device IDs."""

    url = f"{_ASSET_ROUTE}/{{revision}}/{{filename}}"
    name = f"api:{_PANEL}:assets"
    # Browser module loading does not add HA's bearer token. These assets hold no secrets.
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        """Keep the view registered once and serve only the currently mounted revision."""
        self._hass = hass

    async def get(self, request, revision, filename):
        """Return a pinned asset or 404 after unmount or supersession."""
        active = self._hass.data.get(_KEY)
        if active is None or revision != active.revision or filename not in active.scripts:
            raise web.HTTPNotFound()
        return web.Response(body=active.scripts[filename], content_type="text/javascript",
                            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@dataclass(frozen=True)
class MountedZblPanel:
    """Own the Hub panel's fixed asset bytes and device command runtime."""

    hass: HomeAssistant
    runtime: ZblPanelRuntime
    device_id: str
    revision: str
    scripts: dict[str, bytes]
    command_scope: ClassVar[str] = COMMAND_SCOPE

    async def async_close(self) -> None:
        """Unregister the owned view state and drain any confirmed operation."""
        if self.hass.data.get(_KEY) is not self:
            return
        await self.runtime.async_close()
        if self.hass.data.get(_KEY) is self:
            self.hass.data.pop(_KEY)


async def async_mount_zbl_panel(
    hass: HomeAssistant, device_id: str, expected_assets: dict[str, str],
    *, verified_files: dict[str, bytes] | None = None,
) -> MountedZblPanel:
    """Mount a fixed device only after the host approves the extension and asset hashes."""
    if not isinstance(device_id, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", device_id):
        raise ScheduleError("incompatible_device")
    revision, scripts = await hass.async_add_executor_job(
        _checked_assets, dict(expected_assets), dict(verified_files) if verified_files is not None else None,
    )
    if _KEY in hass.data:
        raise ScheduleError("panel_conflict")
    runtime = register_zbl_panel(hass, device_id)
    mount = MountedZblPanel(hass, runtime, device_id, revision, scripts)
    hass.data[_KEY] = mount
    try:
        if _VIEW not in hass.data:
            hass.http.register_view(_PanelAssets(hass))
            hass.data[_VIEW] = True
    except Exception:
        await mount.async_close()
        raise
    return mount
