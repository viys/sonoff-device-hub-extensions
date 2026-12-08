"""Check Dashboard authoring layout and local release provenance."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.generate_manifests import load_dashboard_records
from scripts.prepare_registry import validate_local_cards


class DashboardSourcesTests(unittest.TestCase):
    """Keep review metadata and local modules in their own roots."""

    def setUp(self):
        """Create one fixture for each supported source."""
        self.root = Path(self.enterContext(TemporaryDirectory()))
        upstream = self.root / "upstream"
        upstream.mkdir()
        local = self.root / "local" / "local-card"
        raw = b"export {};"
        self.digest = sha256(raw).hexdigest()
        self.module = local / "v1.0.0" / "local-card.js"
        self.module.parent.mkdir(parents=True)
        self.module.write_bytes(raw)
        for path, card in (
            (local / "card.json", {"id": "local-card", "releases": [{"tag": "v1.0.0", "sha256": self.digest}]}),
            (upstream / "release-card.json", {"id": "release-card", "repository": "owner/release-card",
                "releases": [{"tag": "v1.0.0", "sha256": self.digest}]}),
            (upstream / "branch-card.json", {"id": "branch-card", "repository": "owner/branch-card", "branch": "main",
                "releases": [{"commit": "a" * 40, "sha256": self.digest}]}),
        ):
            path.write_text(json.dumps(card), encoding="utf-8")

    def test_sources_and_verified_local_bytes(self):
        """Collect both upstream modes while hashing the local version file."""
        cards = load_dashboard_records(self.root)
        self.assertEqual([card["id"] for card in cards], ["branch-card", "local-card", "release-card"])
        validate_local_cards({"dashboard": cards}, self.root / "local", 1024)
        self.module.write_bytes(b"// modified")
        with self.assertRaisesRegex(ValueError, "card_digest_mismatch"):
            validate_local_cards({"dashboard": cards}, self.root / "local", 1024)

    def test_upstream_record_requires_repository(self):
        """Check that local records cannot be mixed into the upstream root."""
        (self.root / "upstream" / "wrong.json").write_text('{"id":"wrong"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "invalid upstream card record"):
            load_dashboard_records(self.root)
