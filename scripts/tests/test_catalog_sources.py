"""Verify pinned Quirk and Release resolution without public network access."""

import json
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalog_sources import resolve_card, resolve_quirk
from generate_catalog import REPO_ROOT, load_yaml, main, stage_quirks


class TestCatalogSources(TestCase):
    """Check source verification and reuse of published assets."""

    pin = "1" * 40
    tip = "2" * 40
    quirk = {
        "repository": "owner/upstream", "path": "sonoff/test", "version": "1.0.0",
        "commit": pin, "file": "zhaquirks/sonoff/test.py",
    }
    script = b'QuirkBuilder("SONOFF", "Test model")\n'
    models = {("SONOFF", "Test model")}

    def test_fork_pr_uses_pin(self):
        """The fetched file is from the reviewed commit in the PR's head repo."""
        metadata = [{"head": {"sha": self.tip, "repo": {"full_name": "fork/upstream"}}}, [{"sha": self.pin}]]
        with patch("catalog_sources.github_api", side_effect=metadata), patch("catalog_sources.download", return_value=self.script) as get:
            entry, raw = resolve_quirk("sonoff.test", {**self.quirk, "pr": 17}, self.models)
        get.assert_called_once_with(f"https://raw.githubusercontent.com/fork/upstream/{self.pin}/zhaquirks/sonoff/test.py")
        self.assertEqual(entry["sha256"], sha256(raw).hexdigest())

    def test_advanced_branch_uses_pin(self):
        """A newer branch tip confirms ancestry without replacing the pin."""
        with patch("catalog_sources.github_api", side_effect=[{"commit": {"sha": self.tip}}, {"status": "ahead"}]), patch("catalog_sources.download", return_value=self.script) as get:
            resolve_quirk("sonoff.test", {**self.quirk, "branch": "feature/test"}, self.models)
        self.assertIn(f"/{self.pin}/", get.call_args.args[0])

    def test_invalid_pin_path_and_model_fail(self):
        """Reject unsafe paths, unrelated commits, and mismatched model literals."""
        for source in ({"commit": "bad"}, {"file": "../quirk.py"}):
            with self.assertRaises(ValueError):
                resolve_quirk("sonoff.test", {**self.quirk, "pr": 17, **source}, self.models)
        with patch("catalog_sources.github_api", side_effect=[{"commit": {"sha": self.tip}}, {"status": "diverged"}]):
            with self.assertRaisesRegex(ValueError, "does not belong"):
                resolve_quirk("sonoff.test", {**self.quirk, "branch": "feature"}, self.models)
        with patch("catalog_sources.github_api", return_value={"commit": {"sha": self.pin}}), patch("catalog_sources.download", return_value=b'QuirkBuilder("SONOFF", "Different")'):
            with self.assertRaisesRegex(ValueError, "missing target identities"):
                resolve_quirk("sonoff.test", {**self.quirk, "branch": "feature"}, self.models)

    def test_release_lookup_keeps_last_valid_asset(self):
        """Stable release advances, while transient and missing assets keep a valid baseline."""
        card = {"repository": "owner/card", "asset": "test.js"}
        url = "https://github.com/owner/card/releases/download/v1.2.0/test.js"
        latest = {"id": 42, "tag_name": "v1.2.0", "draft": False, "prerelease": False,
                  "assets": [{"name": "test.js", "browser_download_url": url, "size": 128}]}
        with patch("catalog_sources.github_api", return_value=latest):
            released = resolve_card("test", card, {}, Path())
        self.assertEqual(released["version"], "1.2.0")
        with patch("catalog_sources.github_api", return_value={**latest, "assets": []}):
            self.assertEqual(resolve_card("test", card, released, Path()), released)
        with patch("catalog_sources.github_api", side_effect=OSError("rate limited")):
            self.assertEqual(resolve_card("test", card, released, Path()), released)
            self.assertIsNone(resolve_card("test", card, {}, Path())["release"])
            self.assertIsNone(resolve_card("test", {**card, "asset": "other.js"}, released, Path())["release"])

    def test_local_card_version_comes_from_js(self):
        """The local manifest carries no version or license, and the JS owns its version."""
        key = "tp-wgzba-schedule-card"
        source = load_yaml(REPO_ROOT / "dashboard/local.yaml")[key]
        self.assertNotIn("version", source)
        self.assertNotIn("license", source)
        version = resolve_card(key, source, {}, REPO_ROOT)["version"]
        script = REPO_ROOT / "dashboard/local" / key / source["asset"]
        self.assertEqual(script.read_bytes().splitlines()[0], f"// sonoff_version: {version}".encode())
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "dashboard/local" / key / source["asset"]
            path.parent.mkdir(parents=True)
            for raw in (b"export {};", b"// sonoff_version: 1.0.0\n// sonoff_version: 2.0.0\n"):
                path.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "expected one"):
                    resolve_card(key, source, {}, root)

    def test_stage_retains_previous_and_rejects_version_reuse(self):
        """Retain the previous artifact and prevent a version from taking new bytes."""
        relative = "quirks/sonoff.test/1.0.0/quirk.py"
        first = {"version": "1.0.0", "sha256": sha256(self.script).hexdigest()}
        second_raw = self.script + b"# new\n"
        second = {"version": "1.1.0", "sha256": sha256(second_raw).hexdigest()}
        old = {"quirks": {"sonoff.test": first}}
        current = {"quirks": {"sonoff.test": second}}
        ledger = json.dumps({relative: first["sha256"]}).encode()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with patch("generate_catalog.download", side_effect=[ledger, self.script]):
                stage_quirks(root, "https://example.com", old, current, {"quirks/sonoff.test/1.1.0/quirk.py": second_raw})
            self.assertEqual((root / relative).read_bytes(), self.script)
            wrong = {"quirks": {"sonoff.test": {**second, "version": "1.0.0"}}}
            with patch("generate_catalog.download", return_value=ledger), self.assertRaises(ValueError):
                stage_quirks(root, "https://example.com", old, wrong, {relative: second_raw})

    def test_publish_revision_and_rollback(self):
        """Keep identical output and publish a restored snapshot at a higher revision."""
        url = "https://example.com/catalog.json"
        previous = {"revision": 7, "devices": [{"id": "test"}]}
        restore = {"revision": 6, "devices": [{"id": "old"}]}
        with TemporaryDirectory() as directory:
            output = Path(directory) / "catalog.json"
            args = ["generate_catalog", "--output", str(output), "--published-url", url]
            with patch.object(sys, "argv", args), patch("generate_catalog.read_baseline", return_value=previous), patch(
                "generate_catalog.build_from_sources", return_value=(previous, {}),
            ), patch("generate_catalog.stage_quirks") as stage:
                self.assertEqual(main(), 0)
                stage.assert_not_called()
                self.assertEqual(json.loads(output.read_bytes()), previous)
            with patch.object(sys, "argv", [*args, "--rollback"]), patch(
                "generate_catalog.read_baseline", side_effect=[previous, restore],
            ), patch("generate_catalog.validate_catalog"), patch("generate_catalog.stage_quirks") as stage:
                self.assertEqual(main(), 0)
                stage.assert_called_once()
                self.assertEqual(json.loads(output.read_bytes()), {**restore, "revision": 8})
