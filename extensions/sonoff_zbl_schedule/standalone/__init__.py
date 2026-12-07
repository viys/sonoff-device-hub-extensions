"""Own an independent HA config entry and sidebar for the reviewed ZBL panel."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from aiohttp import web
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError

from .ha_panel import ZblPanelRuntime, register_zbl_panel

DOMAIN = "sonoff_zbl_schedule"
ROUTE = "sonoff-zbl-schedule"
_ACTIVE = f"{DOMAIN}/assets"
_VIEW = f"{DOMAIN}/view"
_ASSETS = ("standalone.js", "panel.js")
_LIMIT = 128 * 1024


@dataclass(frozen=True)
class PanelEntry:
    """Tie the command runtime and immutable assets to one config entry."""

    controller: ZblPanelRuntime
    revision: str
    assets: dict[str, bytes]


class PanelAssets(HomeAssistantView):
    """Serve only packaged modules belonging to the active config entry."""

    url = "/api/sonoff_zbl_schedule/assets/{revision}/{filename}"
    name = "api:sonoff_zbl_schedule:assets"
    # Module loading has no bearer token. Only static code is exposed here.
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        """Read module bytes only from the owning HA instance."""
        self.hass = hass

    async def get(self, request, revision, filename):
        """Revoke superseded URLs without relying on HTTP route removal."""
        active = self.hass.data.get(_ACTIVE)
        if active is None or revision != active.revision or filename not in active.assets:
            raise web.HTTPNotFound()
        return web.Response(body=active.assets[filename], content_type="text/javascript",
                            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


def _read_assets() -> dict[str, bytes]:
    """Load only the two fixed, bounded modules from the installed package."""
    assets = {}
    for name in _ASSETS:
        with Path(__file__).with_name(name).open("rb") as stream:
            content = stream.read(_LIMIT + 1)
        if not 1 <= len(content) <= _LIMIT:
            raise ValueError("invalid_assets")
        assets[name] = content
    return assets


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry[PanelEntry]) -> bool:
    """Start the panel under the extension's own entry and authorization."""
    if _ACTIVE in hass.data or ROUTE in hass.data.get(frontend.DATA_PANELS, {}):
        raise ConfigEntryError("ZBL schedule panel is already registered")
    try:
        assets = await hass.async_add_executor_job(_read_assets)
    except (OSError, ValueError):
        raise ConfigEntryError("ZBL schedule assets are unavailable") from None
    revision = sha256(b"".join(sha256(assets[name]).digest() for name in _ASSETS)).hexdigest()
    if _VIEW not in hass.data:
        hass.http.register_view(PanelAssets(hass))
        hass.data[_VIEW] = True

    controller = register_zbl_panel(hass, entry.data["device_id"], standalone=True)
    active = PanelEntry(controller, revision, assets)
    hass.data[_ACTIVE] = active
    try:
        await panel_custom.async_register_panel(
            hass, ROUTE, f"sonoff-zbl-standalone-{revision}", sidebar_title="ZBL Weekly Schedule",
            sidebar_icon="mdi:calendar-week", module_url=f"/api/sonoff_zbl_schedule/assets/{revision}/standalone.js",
            require_admin=True, config_panel_domain=DOMAIN, config={"device_id": entry.data["device_id"]},
        )
    except Exception:
        # A partial registration must leave neither the route nor commands active.
        frontend.async_remove_panel(hass, ROUTE, warn_if_unknown=False)
        hass.data.pop(_ACTIVE, None)
        await controller.async_close()
        raise ConfigEntryError("Could not register the ZBL schedule panel") from None
    entry.runtime_data = active
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry[PanelEntry]) -> bool:
    """Remove the panel and drain operations confirmed before unloading."""
    active = entry.runtime_data
    if hass.data.get(_ACTIVE) is active:
        frontend.async_remove_panel(hass, ROUTE, warn_if_unknown=False)
        hass.data.pop(_ACTIVE)
        await active.controller.async_close()
    return True
