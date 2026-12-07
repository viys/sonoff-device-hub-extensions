"""Generate local-only SONOFF C1 snapshots and negative fixtures."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Keep in sync with Hub ``DEFAULT_EXTENSIONS_REPOSITORY`` when regenerating fixtures.
REPO = "https://github.com/viys/sonoff-device-hub-extensions"
EXTENSION = "test-sonoff.c1-automation"


def release(version: str) -> dict:
    """Record a stable-version fixture without a downloadable artifact."""
    payload = f"C1 inert digest fixture for {version}\n".encode()
    return {
        "extension_id": EXTENSION,
        "version": version,
        "channel": "stable",
        "source_commit": "a" * 40 if version == "1.0.0" else "b" * 40,
        "release_tag": f"fixture/v{version}",
        "compatibility": {"ha_min": "2026.11.0"},
        "dependencies": [],
        "artifact": {
            "url": f"https://registry-fixture.invalid/c1/v{version}/blueprint.yaml",
            "sha256": sha256(payload).hexdigest(),
            "size_bytes": len(payload),
            "format": "yaml",
            "domain": "automation",
        },
    }


def snapshots() -> tuple[dict, dict]:
    """Create two revisions of one catalog for an unchanged application."""
    first = {
        "schema_version": 1,
        "revision": 1,
        "generated_at": "2026-12-02T01:00:00Z",
        "publishers": [{
            "id": "test-sonoff", "display_name": "C1 Fixture Publisher",
            "repository": REPO, "trust": "test",
        }],
        "devices": [{
            "id": f"test-sonoff-{key}",
            "manufacturer": "SONOFF",
            "model": f"C1-FIXTURE-{key.upper()}",
            "match_rules": [{
                "id": f"test-zha-{key}", "integration": "zha",
                "predicates": {"manufacturer": "SONOFF", field: f"C1-SYNTH-{key.upper()}"},
            }],
        } for key, field in (("a", "model"), ("b", "model_id"))],
        "extensions": [{
            "id": EXTENSION, "publisher_id": "test-sonoff",
            "name": "C1 Synthetic Automation", "type": "blueprint",
            "description": "Synthetic metadata. No real model compatibility or installable artifact.",
            "repository": REPO, "license": "Apache-2.0", "scope": "devices",
            "device_ids": ["test-sonoff-a", "test-sonoff-b"],
        }],
        "releases": [release("1.0.0")],
        "revocations": [],
    }
    second = deepcopy(first)
    second.update(revision=2, generated_at="2026-12-02T02:00:00Z")
    second["releases"].append(release("1.1.0"))
    second["revocations"].append({
        "extension_id": EXTENSION, "version": "1.0.0",
        "sha256": first["releases"][0]["artifact"]["sha256"],
        "reason": "Synthetic superseded fixture", "revoked_at": second["generated_at"],
    })
    return first, second


def main() -> None:
    """Write deterministic files or check that the checked-in fixtures match."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check

    first, second = snapshots()
    duplicate = deepcopy(first)
    duplicate["devices"].append(duplicate["devices"][0])
    dangling = deepcopy(first)
    dangling["extensions"][0]["device_ids"] = ["test-missing"]
    equivocation = deepcopy(second)
    equivocation["extensions"][0]["description"] = "Changed bytes at revision 2"
    mutation = deepcopy(second)
    mutation["revision"] = 3
    mutation["releases"][0]["artifact"]["sha256"] = "c" * 64
    mutation["revocations"][0]["sha256"] = "c" * 64
    inventory = [
        {"id": "fixture-a", "name": "C1 Fixture A", "manufacturer": "SONOFF", "model": "C1-SYNTH-A"},
        {"id": "fixture-b", "name": "C1 Fixture B", "manufacturer": "SONOFF", "model_id": "C1-SYNTH-B"},
        {"id": "fixture-unrelated", "name": "SONOFF in name only", "manufacturer": "C1 Unrelated", "model": "C1-SYNTH-A"},
        {"id": "fixture-unknown", "name": "C1 Fixture Unknown", "manufacturer": "SONOFF"},
    ]
    records = {
        "v1.json": first, "v2.json": second, "duplicate-id.json": duplicate,
        "dangling-reference.json": dangling, "same-revision.json": equivocation,
        "digest-mutation.json": mutation, "inventory.json": inventory,
    }
    files = {
        name: (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()
        for name, data in records.items()
    }
    files["malformed.json"] = b'{"token":"C1_SYNTHETIC_SECRET_MARKER",\n'
    files["duplicate-key.json"] = b'{"schema_version":1,"schema_version":1}\n'
    for name, data in files.items():
        path = ROOT / name
        if check:
            if path.read_bytes() != data:
                parser.error(f"fixture drift: {name}")
        else:
            path.write_bytes(data)


if __name__ == "__main__":
    main()
