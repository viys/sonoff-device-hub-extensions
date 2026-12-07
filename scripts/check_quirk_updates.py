"""Check registered quirk pointers for upstream byte changes.

Reads every quirks/<vendor>/<id>/SOURCE.json, resolves the upstream script
bytes at the pinned commit, and compares the SHA-256 against the approved
digest.  Outputs a JSON summary suitable for CI candidate generation.

Exit codes:
  0  All pointers unchanged or candidates generated successfully.
  1  At least one pointer source is unavailable (alert condition).
"""

import hashlib
import json
import sys
import urllib.request
from pathlib import Path


def resolve_upstream_url(source: dict) -> str:
    """Build the raw content URL for the pinned commit."""
    head = source["head_repository"].rstrip("/")
    # Convert github.com repo URL to raw.githubusercontent.com
    if "github.com" in head:
        raw_host = head.replace("github.com", "raw.githubusercontent.com")
    else:
        raw_host = head
    return f"{raw_host}/{source['source_commit']}/{source['source_path']}"


def check_pointer(source_path: Path) -> dict:
    """Check a single quirk pointer and return a status record."""
    source = json.loads(source_path.read_text(encoding="utf-8"))
    result = {
        "extension_id": source["extension_id"],
        "source_file": str(source_path),
        "approved_sha256": source["sha256"],
        "approved_commit": source["source_commit"],
    }

    url = resolve_upstream_url(source)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "sonoff-hub-ci/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
    except Exception as exc:
        result["status"] = "unavailable"
        result["error"] = str(exc)
        return result

    current_sha256 = hashlib.sha256(data).hexdigest()
    result["current_sha256"] = current_sha256
    result["current_size"] = len(data)

    if current_sha256 == source["sha256"]:
        result["status"] = "unchanged"
    else:
        result["status"] = "candidate"
        result["message"] = (
            f"Upstream bytes changed for {source['extension_id']}: "
            f"approved {source['sha256'][:12]}... -> current {current_sha256[:12]}..."
        )

    return result


def main() -> int:
    quirks_root = Path(__file__).resolve().parent.parent / "quirks"
    if not quirks_root.is_dir():
        print(json.dumps({"error": "quirks/ directory not found"}, indent=2))
        return 1

    pointers = sorted(quirks_root.rglob("SOURCE.json"))
    if not pointers:
        print(json.dumps({"pointers": [], "summary": "No quirk pointers registered."}))
        return 0

    results = [check_pointer(p) for p in pointers]
    has_unavailable = any(r["status"] == "unavailable" for r in results)
    has_candidate = any(r["status"] == "candidate" for r in results)

    summary = {
        "pointers": results,
        "total": len(results),
        "unchanged": sum(1 for r in results if r["status"] == "unchanged"),
        "candidates": sum(1 for r in results if r["status"] == "candidate"),
        "unavailable": sum(1 for r in results if r["status"] == "unavailable"),
    }

    print(json.dumps(summary, indent=2))

    if has_unavailable:
        print("\n::warning::At least one quirk source is unavailable. Review alerts above.", file=sys.stderr)
        return 1

    if has_candidate:
        print("\n::notice::Quirk update candidates detected. Review before approving.", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
