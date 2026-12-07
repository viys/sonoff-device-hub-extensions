"""Prepare a local catalog candidate using the application's canonical validator."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile


REPOSITORY = "https://github.com/viys/sonoff-device-hub-extensions"
DOWNLOADS = REPOSITORY + "/releases/download/"
TAG_PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
YAML_ASSET = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,126}\.ya?ml")
PYTHON_ASSET = re.compile(r"quirk\.py")
RECORD_KEYS = {
    "publishers": ("id",),
    "devices": ("id",),
    "extensions": ("id",),
}


def release_sort_key(item: dict) -> tuple[str, str]:
    """Order releases and revocations by identity without preferring SemVer or Commit."""
    return item["extension_id"], item.get("commit") or item["version"]


def verify_assets(snapshot: dict, assets: Path) -> None:
    """Require exact staged bytes for all version-specific release URLs."""
    if not snapshot["extensions"]:
        raise ValueError("the catalog has no reviewed extension")
    if any(
        publisher["trust"] != "curated" or publisher["repository"] != REPOSITORY
        or publisher["id"].startswith("test-")
        for publisher in snapshot["publishers"]
    ):
        raise ValueError("production candidates require a curated publisher")
    if any(
        extension["repository"] != REPOSITORY or "test-only" in extension["license"].lower()
        for extension in snapshot["extensions"]
    ):
        raise ValueError("extension repository or license is not eligible for release")

    root = assets.resolve(strict=True)
    for release in snapshot["releases"]:
        artifact = release["artifact"]
        if artifact["format"] == "python":
            # Quirk URLs stay as provenance records. Local candidates stage the archive layout.
            relative = Path("quirk") / release["extension_id"] / release["commit"] / "quirk.py"
            path = root.joinpath(*relative.parts)
            if (
                path.resolve(strict=True) != path
                or not path.is_file()
                or path.stat().st_size != artifact["size_bytes"]
                or not PYTHON_ASSET.fullmatch(path.name)
            ):
                raise ValueError(f"unexpected staged quirk asset: {relative.as_posix()}")
            with path.open("rb") as stream:
                if sha256(stream.read(artifact["size_bytes"] + 1)).hexdigest() != artifact["sha256"]:
                    raise ValueError(f"staged asset digest mismatch: {relative.as_posix()}")
            continue

        tag = release["release_tag"]
        prefix = DOWNLOADS + tag + "/"
        filename = artifact["url"].removeprefix(prefix)
        if (
            len(tag) > 128 or not all(TAG_PART.fullmatch(part) for part in tag.split("/"))
            or not artifact["url"].startswith(prefix) or not YAML_ASSET.fullmatch(filename)
        ):
            raise ValueError("artifact does not match the Hub's curated release URL")
        # Mirror the release tag on disk so releases may reuse a filename safely.
        path = root.joinpath(*tag.split("/"), filename)
        if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size != artifact["size_bytes"]:
            raise ValueError(f"unexpected staged asset: {tag}/{filename}")
        with path.open("rb") as stream:
            if sha256(stream.read(artifact["size_bytes"] + 1)).hexdigest() != artifact["sha256"]:
                raise ValueError(f"staged asset digest mismatch: {tag}/{filename}")


def serialize(snapshot: dict) -> bytes:
    """Sort identity-keyed lists and keep the reviewed revision and timestamp."""
    for array, keys in RECORD_KEYS.items():
        snapshot[array].sort(key=lambda item: tuple(item[key] for key in keys))
    snapshot["releases"].sort(key=release_sort_key)
    snapshot["revocations"].sort(key=release_sort_key)
    for device in snapshot["devices"]:
        device["match_rules"].sort(key=lambda rule: rule["id"])
    for extension in snapshot["extensions"]:
        extension["device_ids"].sort()
    return (json.dumps(snapshot, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def main() -> None:
    """Generate an atomically written candidate, without downloading or publishing."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--application", type=Path, required=True)
    parser.add_argument("--manifests", type=Path, required=True, help="Reviewed metadata in catalog wire shape")
    parser.add_argument("--assets", type=Path, required=True, help="Staged asset root containing tag/name")
    parser.add_argument("--previous", type=Path, help="Exact bytes of the current published snapshot")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--schema-version", type=int, choices=(1, 2), default=1,
        help="Use the application v1 or v2 schema; default keeps the existing blueprint path",
    )
    args = parser.parse_args()

    component = args.application.resolve(strict=True) / "custom_components" / "sonoff_device_hub"
    sys.path.insert(0, str(component))
    from registry_schema import CatalogError, load_validator, release_identity, validate_snapshot

    schema_name = f"registry-v{args.schema_version}.schema.json"
    schema_path = component / schema_name
    if args.schema_version == 2:
        # Prefer the packaged copy; fall back to the canonical schemas/ tree for local checkouts.
        canonical = args.application.resolve(strict=True) / "schemas" / schema_name
        if not schema_path.is_file() and canonical.is_file():
            schema_path = canonical
    validator = load_validator(schema_path)
    try:
        snapshot = validate_snapshot(args.manifests.read_bytes(), validator)
        if snapshot["schema_version"] != args.schema_version:
            raise ValueError(
                f"manifest schema_version {snapshot['schema_version']} != --schema-version {args.schema_version}"
            )
        verify_assets(snapshot, args.assets)
        payload = serialize(snapshot)
        validate_snapshot(payload, validator)
        if args.previous is not None:
            previous_bytes = args.previous.read_bytes()
            previous = validate_snapshot(previous_bytes, validator)
            if payload != previous_bytes and snapshot["revision"] <= previous["revision"]:
                raise ValueError("new snapshot requires a higher revision")
            current = {release_identity(item): item["artifact"]["sha256"] for item in snapshot["releases"]}
            # Keep historical identities available even when a release is revoked.
            for item in previous["releases"]:
                if current.get(release_identity(item)) != item["artifact"]["sha256"]:
                    raise ValueError(f"published release missing or changed: {release_identity(item)}")
    except (CatalogError, OSError, ValueError) as error:
        parser.exit(1, f"Catalog rejected: {error}\n")

    # A failed validation never opens or truncates the destination.
    with NamedTemporaryFile(dir=args.output.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(payload)
    try:
        temporary.replace(args.output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Candidate revision {snapshot['revision']}, SHA-256 {sha256(payload).hexdigest()}")


if __name__ == "__main__":
    main()
