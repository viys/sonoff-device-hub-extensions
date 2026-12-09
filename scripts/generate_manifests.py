"""Generate slim catalog index from devices/*.json.

Emits the catalog revision, device IDs, and the Blueprint SemVer map.
Preserves the Quirk versions maintained in registry/index.json.

Usage:
    python scripts/generate_manifests.py --revision N --output registry/index.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = REPO_ROOT / "registry" / "index.json"
QUIRKS_ROOT = REPO_ROOT / "quirks"
BLUEPRINTS_ROOT = REPO_ROOT / "blueprints"
DASHBOARD_ROOT = REPO_ROOT / "dashboard"
_BLUEPRINT_PATH = re.compile(r"^[a-z0-9]+(?:/[A-Za-z0-9._-]+)+\.ya?ml$")
_CARD_REF = re.compile(r"^(upstream|local)/([a-z0-9]+(?:-[a-z0-9]+)*)$")
_SEMVER = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
_EXTENSION_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z0-9]+(?:-[a-z0-9]+)*$")
_HUB_VERSION_COMMENT = re.compile(
    r"(?m)^#\s*sonoff_version:\s*['\"]?(\d+\.\d+\.\d+)['\"]?\s*$",
)


class _BlueprintLoader(yaml.SafeLoader):
    """Accept Home Assistant ``!input`` tags when reading version metadata."""


def _ignore_input(loader: yaml.SafeLoader, node: yaml.Node) -> str:
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    return ""


_BlueprintLoader.add_constructor("!input", _ignore_input)


def card_record_path(ref: str) -> Path:
    """Map a device dashboard path to its authoring JSON file."""
    match = _CARD_REF.fullmatch(ref)
    if match is None:
        raise ValueError(f"invalid dashboard path {ref!r}")
    kind, card_id = match.group(1), match.group(2)
    if kind == "upstream":
        return DASHBOARD_ROOT / "upstream" / f"{card_id}.json"
    return DASHBOARD_ROOT / "local" / card_id / "card.json"


def load_dashboard_records(root: Path) -> list[dict]:
    """Collect upstream records and locally maintained card metadata."""
    cards = []
    for path in sorted((root / "upstream").glob("*.json")):
        card = json.loads(path.read_bytes())
        if card["id"] != path.stem or "repository" not in card:
            raise ValueError(f"invalid upstream card record: {path.name}")
        cards.append(card)
    for path in sorted((root / "local").glob("*/card.json")):
        card = json.loads(path.read_bytes())
        if card["id"] != path.parent.name or "repository" in card:
            raise ValueError(f"invalid local card record: {path.parent.name}")
        version = card.get("version")
        if not isinstance(version, str) or not _SEMVER.fullmatch(version):
            raise ValueError(f"local card {card['id']} missing SemVer version")
        cards.append(card)
    return sorted(cards, key=lambda card: card["id"])


def blueprint_version(relative: str) -> tuple[str, str]:
    """Return (stem, SemVer) from ``# sonoff_version: x.y.z`` comment."""
    path = BLUEPRINTS_ROOT / relative
    text = path.read_text(encoding="utf-8")
    match = _HUB_VERSION_COMMENT.search(text)
    if match is None:
        raise ValueError(f"blueprint {relative}: missing # sonoff_version comment")
    version = match.group(1)
    if not _SEMVER.fullmatch(version):
        raise ValueError(f"blueprint {relative}: invalid SemVer {version!r}")
    document = yaml.load(text, Loader=_BlueprintLoader)
    if not isinstance(document, dict):
        raise ValueError(f"blueprint {relative}: invalid YAML root")
    if "blueprint" not in document or not isinstance(document["blueprint"], dict):
        raise ValueError(f"blueprint {relative}: missing blueprint metadata")
    return Path(relative).stem, version


def quirk_record(quirk_dir: str) -> str:
    """Verify SOURCE.json provenance matches the device path and return its ID."""
    source_path = QUIRKS_ROOT / quirk_dir / "SOURCE.json"
    source = json.loads(source_path.read_text(encoding="utf-8"))
    extension_id = source.get("extension_id") if isinstance(source, dict) else None
    # Version belongs to the registry, while SOURCE.json tracks upstream provenance.
    expected = quirk_dir.replace("/", ".").replace("_", "-")
    if not _EXTENSION_ID.fullmatch(expected) or extension_id != expected:
        raise ValueError(f"quirk {quirk_dir}: invalid extension_id")
    if "version" in source:
        raise ValueError(f"quirk {quirk_dir}: version belongs in registry/index.json")
    return extension_id


def load_catalog_parts(quirk_versions: dict[str, str]) -> tuple[list[str], dict[str, dict]]:
    """Validate authoring files and index Quirk versions against device references."""
    devices_dir = REPO_ROOT / "devices"
    device_ids: list[str] = []
    seen_blueprints: set[str] = set()
    seen_quirks: set[str] = set()
    seen_cards: set[str] = set()
    blueprints: dict[str, dict] = {}
    quirk_paths_by_id: dict[str, str] = {}

    for path in sorted(devices_dir.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        device_id = raw["id"]
        if path.stem != device_id:
            raise ValueError(f"device file stem {path.name!r} must match id {device_id!r}")

        blueprint_paths = list(raw.get("blueprints") or [])
        quirk_paths = list(raw.get("quirks") or [])
        dashboard = list(raw.get("dashboard") or [])
        if len(blueprint_paths) != len(set(blueprint_paths)):
            raise ValueError(f"device {device_id}: duplicate blueprint paths")
        if len(quirk_paths) != len(set(quirk_paths)):
            raise ValueError(f"device {device_id}: duplicate quirk paths")
        if len(dashboard) != len(set(dashboard)):
            raise ValueError(f"device {device_id}: duplicate dashboard paths")

        for relative in blueprint_paths:
            if not _BLUEPRINT_PATH.fullmatch(relative) or ".." in relative.split("/"):
                raise ValueError(f"device {device_id}: invalid blueprint path {relative!r}")
            if not (BLUEPRINTS_ROOT / relative).is_file():
                raise ValueError(f"device {device_id}: missing blueprint file {relative}")
            stem, version = blueprint_version(relative)
            existing = blueprints.get(stem)
            if existing is not None and (existing["path"] != relative or existing["version"] != version):
                raise ValueError(f"blueprint stem {stem} has conflicting path/version entries")
            blueprints[stem] = {"path": relative, "version": version}
            seen_blueprints.add(relative)

        for quirk_dir in quirk_paths:
            normalized = str(quirk_dir).replace("\\", "/").strip("/")
            if not normalized or ".." in normalized.split("/"):
                raise ValueError(f"device {device_id}: invalid quirk path {quirk_dir!r}")
            if not (QUIRKS_ROOT / normalized / "SOURCE.json").is_file():
                raise ValueError(f"device {device_id}: missing SOURCE.json for {normalized}")
            extension_id = quirk_record(normalized)
            existing = quirk_paths_by_id.get(extension_id)
            if existing is not None and existing != normalized:
                raise ValueError(f"quirk {extension_id} has conflicting paths")
            quirk_paths_by_id[extension_id] = normalized
            seen_quirks.add(normalized)

        for ref in dashboard:
            record = card_record_path(ref)
            if not record.is_file():
                raise ValueError(f"device {device_id}: missing dashboard record {ref}")
            card = json.loads(record.read_text(encoding="utf-8"))
            card_id = _CARD_REF.fullmatch(ref).group(2)
            if card.get("id") != card_id:
                raise ValueError(f"device {device_id}: dashboard {ref} id mismatch")
            seen_cards.add(ref)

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
    if quirk_versions.keys() != seen_quirks:
        raise ValueError("registry/index.json Quirk versions must match the device Quirk paths")

    authored = {
        f"upstream/{card['id']}" if "repository" in card else f"local/{card['id']}"
        for card in load_dashboard_records(DASHBOARD_ROOT)
    }
    orphan_cards = sorted(authored - seen_cards)
    if orphan_cards:
        raise ValueError("dashboard card not referenced by any device: " + ", ".join(orphan_cards))

    return device_ids, blueprints


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    try:
        # Keep manually maintained Quirk versions when regenerating either output path.
        quirks = json.loads(INDEX_PATH.read_bytes())["quirks"]
        if not isinstance(quirks, dict) or any(
            not isinstance(version, str) or not _SEMVER.fullmatch(version)
            for version in quirks.values()
        ):
            raise ValueError("registry/index.json requires Quirk SemVer strings by directory path")
        device_ids, blueprints = load_catalog_parts(quirks)
    except (ValueError, OSError, KeyError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    manifest = {
        "schema_version": 1,
        "revision": args.revision,
        "devices": device_ids,
        "blueprints": dict(sorted(
            (entry["path"], entry["version"]) for entry in blueprints.values()
        )),
        "quirks": dict(sorted(quirks.items())),
    }
    args.output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Generated catalog revision {args.revision} with {len(device_ids)} devices, "
        f"{len(blueprints)} blueprints"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
