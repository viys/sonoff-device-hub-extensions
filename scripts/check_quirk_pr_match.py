"""CLI: ensure each vendored quirks/**/quirk.py matches upstream PR tip or branch.

SOURCE.json upstream (mutually exclusive):
  - open PR:  { repository, pr, path }
  - merged:   { repository, ref, path }

Compares SHA-256 of local quirk.py to the raw file at
  refs/pull/<pr>/head/<path>  or  <ref>/<path>.

Exit 0 when every quirk matches; exit 1 on mismatch or fetch/config errors.
"""

from __future__ import annotations

from hashlib import sha256
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
_OWNER_REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,127}$")


def parse_repository(url: str) -> str:
    text = url.strip().rstrip("/")
    if _OWNER_REPO.fullmatch(text):
        return text
    parts = urllib.parse.urlsplit(text if "://" in text else f"https://{text}")
    if parts.netloc not in {"github.com", "www.github.com"}:
        raise ValueError(f"unsupported repository host: {url}")
    segs = [s for s in parts.path.split("/") if s]
    if len(segs) < 2:
        raise ValueError(f"invalid repository URL: {url}")
    repo = f"{segs[0]}/{segs[1].removesuffix('.git')}"
    if not _OWNER_REPO.fullmatch(repo):
        raise ValueError(f"invalid repository URL: {url}")
    return repo


def github_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/octet-stream",
        "Accept-Encoding": "identity",
        "User-Agent": "sonoff-hub-quirk-match/1.0",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _fetch_with_curl(url: str) -> bytes:
    import shutil
    import subprocess
    import tempfile

    curl = shutil.which("curl") or shutil.which("curl.exe")
    if curl is None:
        raise RuntimeError("curl is not available")
    with tempfile.NamedTemporaryFile(delete=False) as handle:
        temp_path = Path(handle.name)
    try:
        subprocess.run(
            [curl, "-fsSL", "--retry", "5", "--retry-all-errors", "-o", str(temp_path), url],
            check=True,
            timeout=180,
        )
        body = temp_path.read_bytes()
        if not body:
            raise RuntimeError("empty curl body")
        return body
    finally:
        temp_path.unlink(missing_ok=True)


def fetch_bytes(url: str) -> bytes:
    """Download raw bytes; prefer curl when present (more reliable for large raw files)."""
    import shutil

    if shutil.which("curl") or shutil.which("curl.exe"):
        return _fetch_with_curl(url)

    last: Exception | None = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers=github_headers())
            with urllib.request.urlopen(req, timeout=120) as resp:
                expected = resp.headers.get("Content-Length")
                chunks: list[bytes] = []
                while True:
                    chunk = resp.read(64 * 1024)
                    if not chunk:
                        break
                    chunks.append(chunk)
                body = b"".join(chunks)
                if not body:
                    raise RuntimeError("empty response body")
                if expected is not None and len(body) != int(expected):
                    raise RuntimeError(f"short read: got {len(body)} expected {expected}")
                return body
        except Exception as exc:  # noqa: BLE001
            last = exc
    assert last is not None
    raise last


def upstream_raw_url(upstream: dict) -> str:
    repo = parse_repository(str(upstream.get("repository", "")))
    path = upstream.get("path")
    if not isinstance(path, str) or not path or ".." in path.split("/") or path.startswith("/"):
        raise ValueError("invalid upstream.path")
    has_pr = "pr" in upstream and upstream["pr"] is not None
    has_ref = "ref" in upstream and upstream["ref"] not in (None, "")
    if has_pr and has_ref:
        raise ValueError("upstream must set either pr or ref, not both")
    if has_pr:
        pr = upstream["pr"]
        if type(pr) is not int or pr < 1:
            raise ValueError("invalid upstream.pr")
        tip = f"refs/pull/{pr}/head"
    elif has_ref:
        ref = str(upstream["ref"]).strip().lstrip("/")
        if not _REF.fullmatch(ref) or ".." in ref.split("/"):
            raise ValueError("invalid upstream.ref")
        tip = ref
    else:
        raise ValueError("upstream requires pr or ref")
    return f"https://raw.githubusercontent.com/{repo}/{tip}/{path}"


def check_one(source_path: Path) -> dict:
    quirk_dir = source_path.parent
    local_path = quirk_dir / "quirk.py"
    record: dict = {
        "extension_id": None,
        "source_file": str(source_path.relative_to(ROOT)).replace("\\", "/"),
        "local_file": str(local_path.relative_to(ROOT)).replace("\\", "/"),
    }
    try:
        source = json.loads(source_path.read_text(encoding="utf-8"))
        if not isinstance(source, dict):
            raise ValueError("SOURCE.json must be an object")
        extension_id = source.get("extension_id")
        upstream = source.get("upstream")
        record["extension_id"] = extension_id
        if not isinstance(extension_id, str) or not extension_id:
            raise ValueError("missing extension_id")
        if not isinstance(upstream, dict):
            raise ValueError("missing upstream object")
        if not local_path.is_file():
            raise FileNotFoundError(f"missing {local_path.name}")
        local = local_path.read_bytes()
        if not local:
            raise ValueError("local quirk.py is empty")
        url = upstream_raw_url(upstream)
        record["upstream_url"] = url
        remote = fetch_bytes(url)
        local_digest = sha256(local).hexdigest()
        remote_digest = sha256(remote).hexdigest()
        record["local_sha256"] = local_digest
        record["remote_sha256"] = remote_digest
        record["local_size"] = len(local)
        record["remote_size"] = len(remote)
        if local != remote:
            record["status"] = "mismatch"
            record["message"] = "local quirk.py differs from upstream tip"
            return record
        record["status"] = "match"
        record["message"] = "ok"
        return record
    except Exception as exc:  # noqa: BLE001
        record["status"] = "error"
        record["message"] = f"{type(exc).__name__}: {exc}"
        return record


def main() -> int:
    sources = sorted(ROOT.glob("quirks/**/SOURCE.json"))
    if not sources:
        print(json.dumps({"ok": False, "error": "no quirks/**/SOURCE.json found"}, indent=2))
        return 1
    results = [check_one(path) for path in sources]
    failed = [item for item in results if item.get("status") != "match"]
    payload = {
        "ok": not failed,
        "checked": len(results),
        "failed": len(failed),
        "results": results,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
