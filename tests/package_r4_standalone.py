"""Build two versioned local HA integration ZIPs for the R4 lifecycle test."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "extensions" / "sonoff_zbl_schedule"
DOMAIN = "sonoff_zbl_schedule"


def main() -> None:
    """Package the existing editor and protocol behind a separate HA manifest."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    files = {
        name: (SOURCE / name).read_bytes().replace(b"\r\n", b"\n")
        for name in ("controller.py", "ha_panel.py", "panel.js", "schedule.py", "wire.py", "zha_transport.py")
    }
    for name in ("__init__.py", "config_flow.py", "standalone.js"):
        files[name] = (SOURCE / "standalone" / name).read_bytes().replace(b"\r\n", b"\n")
    files["LICENSE"] = (ROOT / "LICENSE").read_bytes().replace(b"\r\n", b"\n")
    files["translations/en.json"] = json.dumps({"config": {
        "step": {"user": {"title": "ZBL Weekly Schedule", "data": {"device_id": "ZHA valve"}}},
        "abort": {"already_configured": "The schedule panel is already configured."},
    }}).encode()

    pins = {}
    for version in ("0.1.0", "0.1.1"):
        candidate = dict(files)
        manifest = {
            "domain": DOMAIN, "name": "ZBL Weekly Schedule", "version": version,
            "config_flow": True, "integration_type": "service", "iot_class": "local_push",
            "dependencies": ["frontend", "http", "panel_custom", "websocket_api"],
            "after_dependencies": ["zha"], "requirements": [],
            "documentation": "https://github.com/viys/sonoff-device-hub-extensions", "codeowners": [],
        }
        candidate["manifest.json"] = json.dumps(manifest, sort_keys=True).encode()
        if version == "0.1.1":
            # This local fixture UI marker makes the installed version observable.
            label = b"<h2>Weekly schedule</h2>"
            assert candidate["panel.js"].count(label) == 1
            candidate["panel.js"] = candidate["panel.js"].replace(label, b"<h2>Weekly schedule (R4 update)</h2>")
        output = args.output / f"{DOMAIN}-{version}.zip"
        with ZipFile(output, "w") as archive:
            for name, raw in sorted(candidate.items()):
                item = ZipInfo(f"custom_components/{DOMAIN}/{name}")
                item.create_system = 3
                item.external_attr = 0o100644 << 16
                archive.writestr(item, raw)
        with ZipFile(output) as archive:
            assert archive.testzip() is None
            assert all(archive.read(f"custom_components/{DOMAIN}/{name}") == raw for name, raw in candidate.items())
        pins[version] = {"filename": output.name, "sha256": sha256(output.read_bytes()).hexdigest()}
    (args.output / "local-pins.json").write_text(json.dumps(pins, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
