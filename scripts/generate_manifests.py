"""Generate catalog manifests from monorepo source inputs.

Reads blueprints/extensions.toml, quirks/*/SOURCE.json, and devices/*.json
to produce a complete v2 catalog manifest JSON suitable for prepare_registry.py.

Usage:
    python scripts/generate_manifests.py --revision N --output manifests.json
"""

import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:
    import tomli as tomllib  # Python < 3.11

REPO_ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = "https://github.com/viys/sonoff-device-hub-extensions"
DOWNLOADS = REPOSITORY + "/releases/download/"


def load_devices() -> list[dict]:
    """Load all device definitions from devices/*.json."""
    devices_dir = REPO_ROOT / "devices"
    devices = []
    for path in sorted(devices_dir.glob("*.json")):
        devices.append(json.loads(path.read_text(encoding="utf-8")))
    return devices


def load_blueprints() -> tuple[list[dict], list[dict]]:
    """Load blueprint extensions and releases from extensions.toml + YAML files."""
    toml_path = REPO_ROOT / "blueprints" / "extensions.toml"
    with open(toml_path, "rb") as f:
        config = tomllib.load(f)

    extensions = []
    releases = []
    for stem, entry in config.get("blueprints", {}).items():
        yaml_path = REPO_ROOT / "blueprints" / "automation" / "sonoff" / f"{stem}.yaml"
        if not yaml_path.is_file():
            print(f"WARNING: Blueprint YAML not found: {yaml_path}", file=sys.stderr)
            continue

        data = yaml_path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        size = len(data)

        ext_id = entry["extension_id"]
        version = entry["version"]
        tag = f"extension/{ext_id}/v{version}"

        extensions.append({
            "id": ext_id,
            "name": entry.get("name", stem.replace("_", " ").title()),
            "description": f"Curated SONOFF blueprint: {stem}",
            "type": "blueprint",
            "publisher_id": "sonoff",
            "repository": REPOSITORY,
            "scope": "devices",
            "license": entry.get("license", "Owner authorized"),
            "device_ids": entry["device_ids"],
        })

        source_commit = entry.get("source_commit", "0" * 40)

        releases.append({
            "extension_id": ext_id,
            "version": version,
            "revision_kind": "semver",
            "channel": "stable",
            "release_tag": tag,
            "source_commit": source_commit,
            "compatibility": {"ha_min": "2026.11.0"},
            "dependencies": [],
            "artifact": {
                "url": f"{DOWNLOADS}{tag}/blueprint.yaml",
                "format": "yaml",
                "domain": "automation",
                "sha256": digest,
                "size_bytes": size,
            },
        })

    return extensions, releases


def load_quirks() -> tuple[list[dict], list[dict]]:
    """Load quirk extensions and releases from quirks/*/SOURCE.json."""
    quirks_root = REPO_ROOT / "quirks"
    extensions = []
    releases = []

    for source_path in sorted(quirks_root.rglob("SOURCE.json")):
        source = json.loads(source_path.read_text(encoding="utf-8"))
        ext_id = source["extension_id"]

        extensions.append({
            "id": ext_id,
            "name": f"{ext_id.split('.')[-1].upper()} Quirk",
            "description": f"Reviewed quirk from PR #{source['current_pr']['number']}.",
            "type": "zha_quirk",
            "publisher_id": "sonoff",
            "repository": REPOSITORY,
            "scope": "devices",
            "license": source.get("source_spdx_license", "Unknown"),
            "device_ids": source.get("device_ids", []),
            "current_pr": source["current_pr"],
        })

        head = source["head_repository"].rstrip("/")
        raw_host = head.replace("github.com", "raw.githubusercontent.com")
        commit = source["source_commit"]

        releases.append({
            "extension_id": ext_id,
            "revision_kind": "git_commit",
            "commit": commit,
            "publication_sequence": source.get("publication_sequence", 1),
            "channel": "stable",
            "compatibility": {"ha_min": "2026.11.0"},
            "dependencies": [],
            "source": {
                "pr": source["current_pr"],
                "head_repository": source["head_repository"],
                "path": source["source_path"],
                "blob_sha": source["blob_sha"],
            },
            "artifact": {
                "url": f"{raw_host}/{commit}/{source['source_path']}",
                "format": "python",
                "sha256": source["sha256"],
                "size_bytes": source["size_bytes"],
            },
        })

    return extensions, releases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    devices = load_devices()
    bp_ext, bp_rel = load_blueprints()
    qk_ext, qk_rel = load_quirks()

    manifest = {
        "schema_version": 2,
        "revision": args.revision,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "publishers": [
            {
                "id": "sonoff",
                "display_name": "SONOFF",
                "repository": REPOSITORY,
                "trust": "curated",
            }
        ],
        "devices": devices,
        "extensions": bp_ext + qk_ext,
        "releases": bp_rel + qk_rel,
        "revocations": [],
    }

    payload = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    args.output.write_text(payload, encoding="utf-8")
    print(f"Generated manifest revision {args.revision} with {len(manifest['extensions'])} extensions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
