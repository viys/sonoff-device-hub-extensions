"""Check registered quirk pointers via GitHub PR API.

Maintenance input is PR-centric: current_pr + source_path.
CI resolves the live tip (open PR head, or base default branch after merge),
fetches script bytes, and compares SHA-256 to the approved digest in SOURCE.json.

Approved head_repository / source_commit / sha256 remain the published pin for
catalog generation; this script only reports candidates and does not mutate them.

Exit codes:
  0  All pointers unchanged, or candidates reported successfully.
  1  At least one pointer source is unavailable (alert condition).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def github_headers(*, accept: str = "application/vnd.github+json") -> dict[str, str]:
    headers = {
        "Accept": accept,
        "User-Agent": "sonoff-hub-ci/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _read_response(resp) -> bytes:
    data = resp.read()
    length = resp.headers.get("Content-Length")
    if length is not None and len(data) != int(length):
        raise IncompleteReadError(f"short read: got {len(data)} expected {length}")
    return data


class IncompleteReadError(OSError):
    """Raised when an HTTP body is shorter than Content-Length."""


def http_json(url: str, *, attempts: int = 3) -> object:
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            req = urllib.request.Request(url, headers=github_headers())
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(_read_response(resp).decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    assert last_error is not None
    raise last_error


def fetch_repo_file(repo_html_url: str, commit: str, path: str) -> tuple[bytes, str]:
    """Fetch file bytes via authenticated Contents API. Returns (bytes, raw_url)."""
    owner, repo = parse_github_repo(repo_html_url)
    api_url = (
        f"https://api.github.com/repos/{owner}/{repo}/contents/"
        f"{urllib.parse.quote(path)}?ref={urllib.parse.quote(commit)}"
    )
    payload = http_json(api_url)
    if not isinstance(payload, dict):
        raise RuntimeError(f"unexpected contents payload for {path}")
    raw_url = payload.get("download_url") or raw_content_url(repo_html_url, commit, path)
    encoding = payload.get("encoding")
    content = payload.get("content")
    if encoding == "base64" and isinstance(content, str):
        return base64.b64decode(content), raw_url
    # Large files may omit inline content; fall back to download_url with auth-capable retry.
    if not raw_url:
        raise RuntimeError(f"no downloadable content for {path}@{commit}")
    last_error: Exception | None = None
    for _ in range(3):
        try:
            req = urllib.request.Request(raw_url, headers=github_headers(accept="*/*"))
            with urllib.request.urlopen(req, timeout=60) as resp:
                return _read_response(resp), raw_url
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    assert last_error is not None
    raise last_error


def parse_github_repo(url: str) -> tuple[str, str]:
    """Return (owner, repo) from a github.com repository URL."""
    parts = urllib.parse.urlsplit(url)
    if parts.netloc not in {"github.com", "www.github.com"}:
        raise ValueError(f"unsupported repository host: {url}")
    segs = [s for s in parts.path.split("/") if s]
    if len(segs) < 2:
        raise ValueError(f"invalid repository URL: {url}")
    return segs[0], segs[1].removesuffix(".git")


def raw_content_url(repo_html_url: str, commit: str, path: str) -> str:
    owner, repo = parse_github_repo(repo_html_url)
    return f"https://raw.githubusercontent.com/{owner}/{repo}/{commit}/{path}"


def resolve_tip_from_pr(source: dict) -> dict:
    """Resolve live tip repository + commit from current_pr via GitHub API."""
    pr_meta = source["current_pr"]
    owner, repo = parse_github_repo(pr_meta["repository"])
    number = pr_meta["number"]
    pr = http_json(f"https://api.github.com/repos/{owner}/{repo}/pulls/{number}")

    path = source["source_path"]
    state = pr.get("state")
    merged = bool(pr.get("merged"))

    if state == "open":
        head = pr.get("head") or {}
        head_repo = head.get("repo")
        sha = head.get("sha")
        if not head_repo or not sha:
            raise RuntimeError("open PR is missing head.repo or head.sha")
        tip_repo = head_repo["html_url"]
        tip_commit = sha
        tracking = "pr_head"
    elif merged:
        base = pr.get("base") or {}
        base_repo = base.get("repo") or {}
        tip_repo = base_repo.get("html_url") or pr_meta["repository"]
        base_owner, base_name = parse_github_repo(tip_repo)
        default_branch = base_repo.get("default_branch") or base.get("ref") or "master"
        commits = http_json(
            "https://api.github.com/repos/"
            f"{base_owner}/{base_name}/commits"
            f"?path={urllib.parse.quote(path)}&sha={urllib.parse.quote(default_branch)}&per_page=1"
        )
        if not isinstance(commits, list) or not commits:
            raise RuntimeError(
                f"merged PR but no commits found for {path} on {default_branch}"
            )
        tip_commit = commits[0]["sha"]
        tracking = "base_default_branch"
    else:
        raise RuntimeError(f"PR #{number} is closed without merge")

    return {
        "pr_state": "merged" if merged else state,
        "tracking": tracking,
        "head_repository": tip_repo.rstrip("/"),
        "source_commit": tip_commit,
        "source_path": path,
        "raw_url": raw_content_url(tip_repo, tip_commit, path),
    }


def check_pointer(source_path: Path) -> dict:
    """Check a single quirk pointer and return a status record."""
    source = json.loads(source_path.read_text(encoding="utf-8"))
    result = {
        "extension_id": source["extension_id"],
        "source_file": str(source_path),
        "approved_sha256": source["sha256"],
        "approved_commit": source["source_commit"],
        "approved_head_repository": source.get("head_repository"),
        "pr": source.get("current_pr"),
    }

    try:
        tip = resolve_tip_from_pr(source)
        data, raw_url = fetch_repo_file(
            tip["head_repository"], tip["source_commit"], tip["source_path"]
        )
    except Exception as exc:  # noqa: BLE001 - surface any fetch/resolve failure
        result["status"] = "unavailable"
        result["error"] = str(exc)
        return result

    current_sha256 = hashlib.sha256(data).hexdigest()
    result.update(
        {
            "pr_state": tip["pr_state"],
            "tracking": tip["tracking"],
            "current_head_repository": tip["head_repository"],
            "current_commit": tip["source_commit"],
            "current_sha256": current_sha256,
            "current_size": len(data),
            "raw_url": raw_url,
        }
    )

    if current_sha256 == source["sha256"] and tip["source_commit"] == source["source_commit"]:
        result["status"] = "unchanged"
        return result

    if current_sha256 == source["sha256"]:
        # Same bytes, newer commit tip (rebase / identical tree) — still a pin refresh candidate.
        result["status"] = "candidate"
        result["message"] = (
            f"Same digest on a newer tip for {source['extension_id']}: "
            f"{source['source_commit'][:12]}... -> {tip['source_commit'][:12]}... "
            f"(tracking={tip['tracking']})"
        )
    else:
        result["status"] = "candidate"
        result["message"] = (
            f"Upstream bytes changed for {source['extension_id']}: "
            f"approved {source['sha256'][:12]}... -> current {current_sha256[:12]}... "
            f"(tracking={tip['tracking']}, commit {tip['source_commit'][:12]}...)"
        )

    result["proposed"] = {
        "head_repository": tip["head_repository"],
        "source_commit": tip["source_commit"],
        "source_path": tip["source_path"],
        "sha256": current_sha256,
        "size_bytes": len(data),
    }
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
        print(
            "\n::warning::At least one quirk source is unavailable. Review alerts above.",
            file=sys.stderr,
        )
        return 1

    if has_candidate:
        print(
            "\n::notice::Quirk update candidates detected. Review before approving.",
            file=sys.stderr,
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
