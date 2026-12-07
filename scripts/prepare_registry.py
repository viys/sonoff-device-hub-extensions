"""Prepare a local device-first catalog candidate using the Hub v3 validator."""

import argparse
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
HUB_SCHEMA = (
    REPO_ROOT.parent / "sonoff-device-hub" / "custom_components" / "sonoff_device_hub" / "registry-v3.schema.json"
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Generated catalog JSON")
    parser.add_argument("--schema", type=Path, default=HUB_SCHEMA)
    args = parser.parse_args()

    sys.path.insert(0, str(args.schema.parent.parent.parent.parent / "custom_components"))
    try:
        from sonoff_device_hub.registry_schema import CatalogError, load_validator, validate_snapshot
    except ImportError:
        # Fallback when Hub sits beside extensions in the workspace.
        hub_root = REPO_ROOT.parent / "sonoff-device-hub"
        sys.path.insert(0, str(hub_root))
        from custom_components.sonoff_device_hub.registry_schema import (  # type: ignore
            CatalogError, load_validator, validate_snapshot,
        )

    raw = args.manifest.read_bytes()
    try:
        data = validate_snapshot(raw, load_validator(args.schema))
    except CatalogError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps({"revision": data["revision"], "devices": len(data["devices"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
