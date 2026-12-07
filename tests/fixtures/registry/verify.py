"""Validate the local C1 fixtures using the application-owned schema and code."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def main() -> None:
    """Check the exact pinned application inputs and the shared semantic rules."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--application", type=Path, default=ROOT.parents[3] / "sonoff-device-hub",
    )
    app = parser.parse_args().application
    pin = json.loads((ROOT / "application-pin.json").read_bytes())
    schema = app / pin["schema_path"]
    validator = app / pin["validator_path"]
    assert sha256(schema.read_bytes()).hexdigest() == pin["schema_sha256"], "schema digest mismatch"
    validator_digest = sha256(validator.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    revision_pin = json.loads((ROOT / "r2-pin.json").read_bytes())
    r2 = validator_digest == revision_pin["validator_lf_sha256"]
    assert r2 or validator_digest == pin["validator_lf_sha256"], "semantic validator digest mismatch"
    sys.path.insert(0, str(validator.parent))
    from registry_schema import CatalogError, load_validator, validate_snapshot

    rules = load_validator(schema)
    for name, reason in {
        "v1.json": None, "v2.json": None,
        "same-revision.json": None, "digest-mutation.json": None,
        "malformed.json": "invalid_json", "duplicate-key.json": "duplicate_key",
        "duplicate-id.json": "duplicate_id", "dangling-reference.json": "dangling_reference",
    }.items():
        try:
            validate_snapshot((ROOT / name).read_bytes(), rules)
        except CatalogError as error:
            assert str(error) == reason, (name, str(error))
        else:
            assert reason is None, name
        print(f"PASS {name}")
    print(f"Pinned {pin['application_commit']} schema {pin['schema_sha256']}")
    if r2:
        v2 = app / revision_pin["schema_path"]
        candidate = v2.read_bytes().replace(b"\r\n", b"\n")
        assert sha256(candidate).hexdigest() == revision_pin["schema_lf_sha256"], "R2 schema digest mismatch"
        packaged = validator.parent / v2.name
        assert packaged.read_bytes().replace(b"\r\n", b"\n") == candidate, "R2 packaged schema differs"
        document = validate_snapshot((ROOT / "r2-v2.json").read_bytes(), load_validator(v2))
        assert document["schema_version"] == 2
        print(f"PASS r2-v2.json with exact schema and validator pins based on {revision_pin['application_base_commit']}")


if __name__ == "__main__":
    main()
