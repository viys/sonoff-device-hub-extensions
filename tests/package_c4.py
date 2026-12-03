"""Build deterministic C4 test packages and a separate fixture review file."""

from hashlib import sha256
import json
from pathlib import Path
from stat import S_IFREG
import sys
from zipfile import ZIP_STORED, ZipFile, ZipInfo


_ROOT = Path(__file__).resolve().parents[1]
_SOURCE = _ROOT / "extensions" / "sonoff_zbl_schedule"
_SCRIPTS = (
    "controller.py", "ha_mount.py", "ha_panel.py", "mount.js",
    "panel.js", "schedule.py", "wire.py", "zha_transport.py",
)


def build(destination: Path) -> None:
    """Pin complete fixture archives, including all Python, JavaScript and the license."""
    destination.mkdir(parents=True, exist_ok=True)
    base = {name: (_SOURCE / name).read_bytes().replace(b"\r\n", b"\n") for name in _SCRIPTS}
    base["LICENSE"] = (_ROOT / "LICENSE").read_bytes().replace(b"\r\n", b"\n")
    marker = b"<h2>Weekly schedule</h2>"
    if base["panel.js"].count(marker) != 1:
        raise ValueError("C4 fixture update marker is missing or ambiguous")
    pins = {}
    for alias, version in (("v1", "0.1.0"), ("v2", "0.1.1"), ("v3", "0.1.2")):
        files = dict(base)
        if alias != "v1":
            label = f"<h2>Weekly schedule test revision {alias[-1]}</h2>".encode()
            files["panel.js"] = files["panel.js"].replace(marker, label)
        if alias == "v3":
            files["ha_mount.py"] += b"\nFIXTURE_BACKEND_REVISION = 3\n"
        files["panel-manifest.json"] = json.dumps({
            "schema": 1, "id": "sonoff.zbl-weekly-schedule", "version": version,
            "test_only": True, "license": "Apache-2.0",
            "files": {name: sha256(data).hexdigest() for name, data in files.items()},
        }, sort_keys=True, separators=(",", ":")).encode("ascii")
        archive = destination / f"sonoff-zbl-schedule-fixture-{version}.zip"
        with ZipFile(archive, "w", compression=ZIP_STORED) as output:
            for name, data in sorted(files.items()):
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = (S_IFREG | 0o644) << 16
                output.writestr(entry, data)
        pins[alias] = {"version": version, "filename": archive.name, "sha256": sha256(archive.read_bytes()).hexdigest()}
    (destination / "fixture-pins.json").write_text(json.dumps(pins, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
