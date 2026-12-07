"""Generate slim catalog index from devices/*.json.

Emits registry/index.json as { revision, devices: [id, ...] }.
Device blueprints are paths under blueprints/ (e.g. automation/sonoff/foo.yaml).
Quirk paths are dirs under quirks/ (e.g. sonoff/tp_wgzba -> SOURCE.json).

Usage:
    python scripts/generate_manifests.py --revision N --output registry/index.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
QUIRKS_ROOT = REPO_ROOT / "quirks"
BLUEPRINTS_ROOT = REPO_ROOT / "blueprints"
_BLUEPRINT_PATH = re.compile(r"^[a-z0-9]+(?:/[A-Za-z0-9._-]+)+\.ya?ml$")


def load_device_ids() -> list[str]:
    """Validate authoring device files and return sorted ids for the index."""
    devices_dir = REPO_ROOT / "devices"
    device_ids: list[str] = []
    seen_blueprints: set[str] = set()
    seen_quirks: set[str] = set()

    for path in sorted(devices_dir.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        device_id = raw["id"]
        if path.stem != device_id:
            raise ValueError(f"device file stem {path.name!r} must match id {device_id!r}")

        blueprints = list(raw.get("blueprints") or [])
        quirks = list(raw.get("quirks") or [])
        if len(blueprints) != len(set(blueprints)):
            raise ValueError(f"device {device_id}: duplicate blueprint paths")
        if len(quirks) != len(set(quirks)):
            raise ValueError(f"device {device_id}: duplicate quirk paths")

        for relative in blueprints:
            if not _BLUEPRINT_PATH.fullmatch(relative) or ".." in relative.split("/"):
                raise ValueError(f"device {device_id}: invalid blueprint path {relative!r}")
            yaml_path = BLUEPRINTS_ROOT / relative
            if not yaml_path.is_file():
                raise ValueError(f"device {device_id}: missing blueprint file {relative}")
            seen_blueprints.add(relative)

        for quirk_dir in quirks:
            normalized = str(quirk_dir).replace("\\", "/").strip("/")
            if not normalized or ".." in normalized.split("/"):
                raise ValueError(f"device {device_id}: invalid quirk path {quirk_dir!r}")
            source_path = QUIRKS_ROOT / normalized / "SOURCE.json"
            if not source_path.is_file():
                raise ValueError(f"device {device_id}: missing SOURCE.json for {normalized}")
            seen_quirks.add(normalized)

        device_ids.append(device_id)

    orphan_yaml = []
    for path in sorted((BLUEPRINTS_ROOT / "automation" / "sonoff").glob("*.yaml")):
        relative = path.relative_to(BLUEPRINTS_ROOT).as_posix()
        if relative not in seen_blueprints:
            orphan_yaml.append(relative)
    if orphan_yaml:
        raise ValueError("blueprint YAML not referenced by any device: " + ", ".join(orphan_yaml))

    orphan_quirks = []
    for source_path in sorted(QUIRKS_ROOT.rglob("SOURCE.json")):
        rel = source_path.parent.relative_to(QUIRKS_ROOT).as_posix()
        if rel not in seen_quirks:
            orphan_quirks.append(rel)
    if orphan_quirks:
        raise ValueError("quirk SOURCE.json not referenced by any device: " + ", ".join(orphan_quirks))

    return device_ids


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    try:
        device_ids = load_device_ids()
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    manifest = {"revision": args.revision, "devices": device_ids}
    args.output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated catalog revision {args.revision} with {len(device_ids)} device ids")
    return 0


if __name__ == "__main__":
    sys.exit(main())
