# SONOFF TRV-ZBL weekly schedule

The local codec targets the inspected TRV-ZBL source at firmware file version `0x00001006`. It uses private cluster `0xFC11`, command `0x13`, one heating plan per day and zero-based group IDs. Current firmware can return a non-active group without changing the active group. A schedule write requires the selected group to be active. An acknowledgement requires independent read-back for verification.

The codec keeps integer minutes and temperatures in centi-degrees. The ZHA transport requires an initialized SONOFF TRV-ZBL with endpoint 1, the Home Automation profile and cached OTA file version `0x00001006`. It correlates replies by native device, profile, endpoints, cluster, command, transaction number and group. It rejects overlapping firmware updates and does not retry a schedule write.

The panel exposes three admin-only v1 operations. An approved host calls `async_mount_zbl_panel(hass, device_id, expected_assets)` with the selected HA device registry ID and independently reviewed SHA-256 digests for `mount.js` and `panel.js`. Mount verifies both assets before making them available under a fixed local URL. The Hub displays the returned mount inside its existing sidebar page and passes the selected device to `createZblControls`. Host unload calls `async_close()` to invalidate unused approvals, drain confirmed writes, and stop serving the assets.

| Command under `sonoff_device_hub/zbl_schedule/` | Request in addition to `device_id` | Result |
| --- | --- | --- |
| `read` | `group` (0–2) | Original week, active group and an administrator-bound snapshot ID |
| `prepare` | `snapshot_id`, `week` as seven days of `[minute, heat_x100]` pairs | A one-time approval ID, changed days and activation requirement |
| `approve` | `approval_id`, `activate` (explicit Boolean) | Confirmed read-back or an unconfirmed/failed result with attempted and verified days |

The fixture tests exercise the pinned HA authorization decorators and Zigpy framing with a simulated radio. The browser harness opens the editor inside a real Hub config entry and updates the fixture without updating the Hub app. Physical-device compatibility and installation from a reviewed distributed artifact remain to be verified.

Run `python tests/package_c4.py <output-directory>` from the Extensions repository to reproduce the three local fixture ZIPs. Each ZIP carries the full Python and JavaScript package, its file digests, and the Apache-2.0 license. The separate `fixture-pins.json` holds the expected ZIP SHA-256 for the isolated test host. The second fixture changes the frontend editor while retaining the Python files. The third adds a Python marker to verify explicit activation after an HA restart.
