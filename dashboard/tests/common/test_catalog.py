"""Check Dashboard authoring layout for tip-fetch cards."""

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
        local.mkdir(parents=True)
        (local / "local-card.js").write_bytes(b"export {};")
        for path, card in (
            (local / "card.json", {
                "id": "local-card", "title": "Local", "author": "SONOFF",
                "license": "MIT", "integrations": ["zha"], "version": "1.0.0",
            }),
            (upstream / "release-card.json", {
                "id": "release-card", "title": "Release", "author": "Upstream",
                "license": "MIT", "repository": "owner/release-card",
                "integrations": ["mqtt"],
            }),
        ):
            path.write_text(json.dumps(card), encoding="utf-8")

    def test_sources_and_local_tip_asset(self):
        """Collect upstream identity records and require a tip local module."""
        cards = load_dashboard_records(self.root)
        self.assertEqual([card["id"] for card in cards], ["local-card", "release-card"])
        validate_local_cards({"dashboard": cards}, self.root / "local")
        (self.root / "local" / "local-card" / "local-card.js").unlink()
        with self.assertRaisesRegex(ValueError, "missing local card asset"):
            validate_local_cards({"dashboard": cards}, self.root / "local")

    def test_upstream_record_requires_repository(self):
        """Check that local records cannot be mixed into the upstream root."""
        (self.root / "upstream" / "wrong.json").write_text('{"id":"wrong"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "invalid upstream card record"):
            load_dashboard_records(self.root)
