"""Build a complete catalog from the Extensions authoring files."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.parse import urlsplit

import yaml
from jsonschema import ValidationError

from catalog_contract import validate_catalog
from catalog_sources import download, quirk_artifact, resolve_card, resolve_quirk
REPO_ROOT = Path(__file__).resolve().parent.parent
BLUEPRINTS_ROOT = REPO_ROOT / "blueprints"
_BLUEPRINT_VERSION = re.compile(r"(?m)^#[ \t]*sonoff_version:[ \t]*([^\r\n]*)")


class BlueprintLoader(yaml.SafeLoader):
    """Read Home Assistant blueprints without resolving their input placeholders."""


def blueprint_input(loader: yaml.SafeLoader, node: yaml.Node) -> str:
    """Leave Blueprint input values uninterpreted during metadata validation."""
    return loader.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else ""


BlueprintLoader.add_constructor("!input", blueprint_input)


def blueprint_version(relative: str) -> tuple[str, str]:
    """Read a Blueprint's version comment and check that it declares metadata."""
    path = BLUEPRINTS_ROOT / relative
    text = path.read_text(encoding="utf-8")
    comments = _BLUEPRINT_VERSION.findall(text)
    version = comments[0].strip().strip("'\"") if len(comments) == 1 else ""
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError(f"{path}: expected one # sonoff_version: X.Y.Z comment")
    document = yaml.load(text, Loader=BlueprintLoader)
    if not isinstance(document, dict) or not isinstance(document.get("blueprint"), dict):
        raise ValueError(f"{path}: missing Blueprint metadata")
    return path.stem, version


class CatalogLoader(yaml.SafeLoader):
    """Read authoring YAML while rejecting duplicate keys."""

    def construct_mapping(self, node, deep=False):
        """Reject a key redefinition before YAML can overwrite its first value."""
        keys = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in keys:
                raise ValueError(f"{node.start_mark}: invalid or duplicate key {key!r}")
            keys.add(key)
        return super().construct_mapping(node, deep=deep)


def load_yaml(path: Path) -> dict:
    """Read a named authoring document and require a mapping at the root."""
    with path.open(encoding="utf-8") as source:
        document = yaml.load(source, Loader=CatalogLoader)
    if not isinstance(document, dict):
        raise ValueError(f"{path}: expected a YAML mapping")
    return document


def load_devices(path: Path) -> list[dict]:
    """Expand each device in the shared manifest into the Hub's matching model."""
    devices = []
    for device_id, entry in sorted(load_yaml(path).items()):
        if not isinstance(entry, dict):
            raise ValueError(f"{path}: device {device_id} must be a mapping")
        source = dict(entry)
        if source.keys() - {"model", "integrations", "match_rules", "blueprints", "quirks", "dashboard"}:
            raise ValueError(f"{path}: unknown fields for {device_id}")
        integrations = source.pop("integrations", ["zha"])
        if not isinstance(integrations, list) or any(kind not in ("zha", "mqtt") for kind in integrations):
            raise ValueError(f"{path}: invalid integrations")
        if "match_rules" not in source:
            # Preserve IDs and predicates used by the existing catalog.
            source["match_rules"] = [
                {
                    "id": f"{kind}-{device_id}", "integration": kind,
                    "predicates": {"manufacturer": "SONOFF", ("model" if kind == "zha" else "model_id"): source["model"]},
                }
                for kind in integrations
            ]
        devices.append({"id": device_id, "manufacturer": "SONOFF", "blueprints": [], "quirks": [], **source})
    return devices


def build_catalog(revision: int, quirks: dict, cards: dict, devices: list[dict] | None = None) -> dict:
    """Assemble device records, Blueprint versions and resolved extension records."""
    if devices is None:
        devices = load_devices(REPO_ROOT / "devices" / "catalog.yaml")
    blueprints = {}
    paths = {relative for device in devices for relative in device["blueprints"]}
    for relative in sorted(paths):
        # Validate before opening the referenced file.
        if not re.fullmatch(r"[a-z0-9]+(?:/[A-Za-z0-9._-]+)+\.yaml", relative) or ".." in relative.split("/"):
            raise ValueError(f"invalid blueprint path: {relative}")
        stem, version = blueprint_version(relative)
        if stem in blueprints:
            raise ValueError(f"duplicate blueprint ID: {stem}")
        blueprints[stem] = {"path": relative, "version": version}
    unlisted = {path.relative_to(BLUEPRINTS_ROOT).as_posix() for path in BLUEPRINTS_ROOT.rglob("*.yaml")} - paths
    if unlisted:
        raise ValueError(f"unreferenced blueprints: {sorted(unlisted)}")

    document = {
        "schema_version": 2, "revision": revision, "devices": devices,
        "blueprints": blueprints, "quirks": quirks, "dashboard": cards,
    }
    validate_catalog(document)
    return document


def read_baseline(path: Path | None, url: str | None, initialize: bool) -> dict:
    """Load the last good catalog or explicitly initialize an absent Pages site."""
    if path is None and url is None:
        return {}
    try:
        raw = path.read_bytes() if path is not None else download(url)
    except HTTPError as error:
        if initialize and error.code == 404:
            return {}
        raise
    baseline = json.loads(raw)
    validate_catalog(baseline)
    return baseline


def write_catalog(path: Path, document: dict) -> None:
    """Atomically replace a local catalog so HA never reads a partial rebuild."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    with NamedTemporaryFile(mode="wb", dir=path.parent, delete=False) as temporary:
        temp_path = Path(temporary.name)
        temporary.write(data.encode("utf-8"))
    try:
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def stage_quirks(directory: Path, url: str, previous: dict, current: dict, blobs: dict) -> None:
    """Stage new and last-published artifact paths, verifying immutable content."""
    ledger = {}
    if previous:
        ledger = json.loads(download(f"{url}/quirk-checksums.json"))
        for key, entry in previous["quirks"].items():
            relative = quirk_artifact(key, entry)
            if ledger.get(relative) != entry["sha256"]:
                raise ValueError(f"published Quirk checksum is inconsistent: {relative}")
            if relative not in blobs:
                blobs[relative] = download(f"{url}/{relative}")
            if sha256(blobs[relative]).hexdigest() != entry["sha256"]:
                raise ValueError(f"published Quirk file is inconsistent: {relative}")
    for key, entry in current["quirks"].items():
        relative = quirk_artifact(key, entry)
        old = ledger.setdefault(relative, entry["sha256"])
        if old != entry["sha256"]:
            raise ValueError(f"changed Quirk bytes require a new version: {relative}")
        if relative not in blobs:
            blobs[relative] = download(f"{url}/{relative}")
        if sha256(blobs[relative]).hexdigest() != entry["sha256"]:
            raise ValueError(f"staged Quirk file does not match the catalog: {relative}")

    # The ledger retains checksums for retired versions without retaining their files.
    write_catalog(directory / "quirk-checksums.json", ledger)
    if previous:
        write_catalog(directory / "catalog.previous.json", previous)
    for relative, raw in blobs.items():
        target = directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    shutil.copyfile(REPO_ROOT / "LICENSE", directory / "LICENSE")


def build_from_sources(revision: int, previous: dict) -> tuple[dict, dict]:
    """Resolve authoring data before building the validated wire document."""
    devices = load_devices(REPO_ROOT / "devices" / "catalog.yaml")
    quirks, blobs = {}, {}
    for key, source in load_yaml(REPO_ROOT / "quirks" / "catalog.yaml").items():
        models = {
            (rule["predicates"]["manufacturer"], rule["predicates"]["model"])
            for device in devices if source["path"] in device["quirks"]
            for rule in device["match_rules"] if rule["integration"] == "zha"
        }
        entry, raw = resolve_quirk(key, source, models)
        quirks[key] = entry
        blobs[quirk_artifact(key, entry)] = raw

    old_cards = previous.get("dashboard", {})
    cards = {}
    for kind in ("local", "upstream"):
        manifest = REPO_ROOT / "dashboard" / f"{kind}.yaml"
        for key, source in load_yaml(manifest).items():
            if key in cards or not isinstance(source, dict) or ("repository" in source) != (kind == "upstream"):
                raise ValueError(f"{manifest}: duplicate card or incorrect source kind: {key}")
            cards[key] = resolve_card(key, source, old_cards.get(key, {}), REPO_ROOT)
    return build_catalog(revision, quirks, cards, devices), blobs


def main() -> int:
    """Generate a fork preview or a production Pages artifact from the same sources."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    baseline_source = parser.add_mutually_exclusive_group()
    baseline_source.add_argument("--previous", type=Path, help="Last valid catalog for Release fallback")
    baseline_source.add_argument("--published-url", help="Official catalog URL and Pages build baseline")
    parser.add_argument("--initialize", action="store_true", help="Initialize only if the official URL returns 404")
    parser.add_argument("--rollback", action="store_true", help="Republish the previous official snapshot with a new revision")
    args = parser.parse_args()
    url = args.published_url
    if url and (
        urlsplit(url).scheme != "https" or not url.endswith("/catalog.json")
        or args.output.name != "catalog.json"
    ):
        parser.error("a Pages build requires an HTTPS /catalog.json URL and a catalog.json output")
    if args.initialize and not url:
        parser.error("--initialize requires --published-url")
    if args.rollback and (not url or args.initialize):
        parser.error("--rollback requires --published-url and an existing publication")

    try:
        previous = read_baseline(args.previous, url, args.initialize)
        revision = previous.get("revision", 3 if url else 1)
        if args.rollback:
            restored = read_baseline(None, url.replace("/catalog.json", "/catalog.previous.json"), False)
            if restored["revision"] >= revision:
                raise ValueError("rollback snapshot must be older than the current snapshot")
            catalog, blobs = {**restored, "revision": revision}, {}
        else:
            catalog, blobs = build_from_sources(revision, previous)
        changed = catalog != previous
        if url and changed:
            if previous:
                catalog["revision"] += 1
                validate_catalog(catalog)
            stage_quirks(args.output.parent, url.removesuffix("/catalog.json"), previous, catalog, blobs)
        write_catalog(args.output, catalog)
        if url and (github_output := os.environ.get("GITHUB_OUTPUT")):
            with open(github_output, "a", encoding="utf-8") as stream:
                stream.write(f"changed={str(changed).lower()}\n")
    except (ValueError, ValidationError, OSError, KeyError, TypeError, SyntaxError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Generated catalog revision {catalog['revision']} with {len(catalog['devices'])} devices")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
