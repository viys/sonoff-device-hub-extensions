"""Validate a generated index and its device bindings against the Hub schema."""

import argparse
from hashlib import sha256
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
HUB_SCHEMA = (
    REPO_ROOT.parent / "sonoff-device-hub" / "custom_components" / "sonoff_device_hub" / "registry-v4.schema.json"
)


def card_file(ref: str) -> Path:
    """Resolve an upstream|local/<id> device reference to its authoring file."""
    kind, _, card_id = ref.partition("/")
    if kind == "upstream":
        return REPO_ROOT / "dashboard" / "upstream" / f"{card_id}.json"
    return REPO_ROOT / "dashboard" / "local" / card_id / "card.json"


def validate_local_cards(data: dict, directory: Path, limit: int) -> None:
    """Verify that all retained local versions match their approved digest."""
    for card in data["dashboard"]:
        if "repository" in card:
            continue
        for release in card["releases"]:
            if release.get("withdrawn"):
                continue
            asset = card.get("asset", f"{card['id']}.js")
            path = directory / card["id"] / release["tag"] / asset
            with path.open("rb") as stream:
                content = stream.read(limit + 1)
            if not 0 < len(content) <= limit or sha256(content).hexdigest() != release["sha256"]:
                raise ValueError("card_digest_mismatch")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Generated catalog JSON")
    parser.add_argument("--schema", type=Path, default=HUB_SCHEMA)
    parser.add_argument("--previous", type=Path, help="Previously published resolved snapshot to check for rewrites")
    args = parser.parse_args()

    # Load the Hub's shared validator from the sibling checkout.
    sys.path.insert(0, str(HUB_SCHEMA.parent))
    from registry_schema import (
        load_card_validator, load_device_validator, load_index_validator, load_resolved_validator,
        validate_card, validate_card_history, validate_device, validate_index, validate_resolved,
    )
    from registry_schema import MAX_BODY, card_id_from_ref

    try:
        raw = args.manifest.read_bytes()
        index_validator = load_index_validator(args.schema)
        data = validate_index(raw, index_validator)
        device_validator = load_device_validator(args.schema)
        card_validator = load_card_validator(args.schema)
        devices = [
            validate_device((REPO_ROOT / "devices" / f"{device_id}.json").read_bytes(), device_id, device_validator)
            for device_id in data["devices"]
        ]
        refs: list[str] = []
        seen: set[str] = set()
        for device in devices:
            for ref in device.get("dashboard", []):
                if ref in seen:
                    continue
                seen.add(ref)
                refs.append(ref)
        cards = []
        for ref in refs:
            card_id = card_id_from_ref(ref)
            cards.append(validate_card(card_file(ref).read_bytes(), card_id, card_validator))
        resolved = validate_resolved(
            {**data, "devices": devices, "dashboard": cards},
            load_resolved_validator(args.schema),
        )
        validate_local_cards(resolved, REPO_ROOT / "dashboard" / "local", MAX_BODY)
        if args.previous:
            previous = json.loads(args.previous.read_text(encoding="utf-8"))
            validate_card_history(validate_resolved(previous, load_resolved_validator(args.schema)), resolved)
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps({"revision": data["revision"], "devices": len(data["devices"]),
                      "dashboard": len(cards)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
