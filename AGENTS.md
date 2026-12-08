# AGENTS.md — SONOFF Device Hub Extensions

## Repository

- This repository owns SONOFF Blueprint YAML in `blueprints/`, vendored Quirks and their `SOURCE.json` in `quirks/`, device metadata in `devices/`, and the generated index in `registry/`. The [Hub](https://github.com/viys/sonoff-device-hub) owns the integration, catalog client, and shared schema.
- Use the current source, device records, and tests to verify behavior and compatibility. Keep the README focused on the current layout, usage, and validation commands.

## Changes

- Make the smallest change that addresses the root cause. Reuse existing code before adding helpers. Document new functions and comment important steps inline. Check applicable timing, state transitions, concurrency, and timeouts.
- Preserve source attribution and licenses. Keep each vendored Quirk with its source record and check it against the designated upstream source. Validate device references and regenerate the index with the repository tools when catalog inputs change.
- Get explicit approval for a release, a production catalog change, a destructive operation, or a write to a real device.

## Tests and CI

- Name tests, fixtures, and runners by behavior. Match each Blueprint test name to its YAML filename stem. Use names such as `test_catalog_references.py` and `test_quirk_upstream_match.py` for repository checks.
- When reorganizing tests, preserve feature and regression coverage. Update imports, fixture paths, test discovery, and CI commands together. Remove checks that only exercise retired behavior or an absent publishing workflow after verifying what they cover.
- Reuse a single set of checks for push, pull request, and manual runs. Keep the Quirk upstream comparison and use read-only permissions for normal CI. Run the relevant checks with `gh workflow run` and verify the result with `gh run watch --exit-status` or `gh pr checks --watch`. Report what passed and what remains unverified.
