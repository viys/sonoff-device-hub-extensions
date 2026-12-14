# Contributing to SONOFF Device Hub Extensions

English · [简体中文](docs/CONTRIBUTING.zh-CN.md)

This repository maintains device and extension data. [SONOFF Device Hub](https://github.com/viys/sonoff-device-hub) maintains the Home Assistant integration and the shared catalog contract. Include the extension definition, device references, and relevant tests in the same change.

Everyday work lands on the `dev` branch. Production GitHub Pages `/catalog.json` is published from `master`. Preview Pages `/preview/catalog.json` is published from `dev` for Hub **Catalog source → Paste URL** validation before promotion.

## Add a device or matching rule

1. Add a stable device ID to [`devices/catalog.yaml`](devices/catalog.yaml) and set `model` and `integrations`.
2. Check the device identifiers recorded in Home Assistant. The default rules match the `SONOFF` manufacturer. ZHA uses `model`, and Zigbee2MQTT uses `model_id` under the `mqtt` integration. For exceptions, define `match_rules` according to the shared schema.
3. Reference existing extension IDs in the device's `blueprints`, `quirks`, or `dashboard` list. A device entry can omit extension references when you are only adding a model.
4. If user-facing compatibility changes, describe the affected models, integrations, and verified prerequisites in the pull request.

## Add or update a Blueprint

1. Put the automation YAML in [`blueprints/automation/sonoff/`](blueprints/automation/sonoff). Use the filename without `.yaml` as the Blueprint ID. Put `# sonoff_version: X.Y.Z` on the first line and update the version when the Blueprint changes.
2. Describe the roles and required devices or entities in the YAML, and declare the minimum Home Assistant version.
3. Add the ID to each applicable device's `blueprints` list. Add or update the matching `test_<filename>.py` in [`blueprints/tests/`](blueprints/tests). Cover supported integrations, input validation, and any state transitions or timing affected by the change.

## Register or update a ZHA Quirk

1. In [`quirks/catalog.yaml`](quirks/catalog.yaml), set `repository`, `file`, the full 40-character `commit`, and a SemVer `version`. Use either `pr` or `branch` to identify the source of the commit.
2. Add the ID to each applicable device's `quirks` list. Confirm that the upstream script explicitly registers the ZHA manufacturer and model for every referenced device, including when several models share one Quirk.
3. Document the upstream change and version when updating a source. Local generation writes the pinned download URL. The publishing build checks commit provenance, the upstream script, and the device identities online.

## Add or update a Dashboard card

| Source | How to register it |
| --- | --- |
| First-party card | Put the JavaScript file in [`dashboard/sonoff/`](dashboard/sonoff) and place `// sonoff_version: X.Y.Z` on the first line. Add the card metadata and supported `integrations` under `sonoff` in [`dashboard/catalog.yaml`](dashboard/catalog.yaml). |
| Third-party card | Add the `repository`, title, author, license, and `integrations` under `upstream` in `dashboard/catalog.yaml`. The upstream project must publish a stable GitHub Release with a JavaScript asset. The default asset name is `<id>.js`. Set `asset` if the filename differs. |

Add the card ID to the device's `dashboard` list and use the card's `integrations` to specify supported integrations. For third-party cards, verify the license, Release asset, and entity requirements. Use the offline catalog to check device references. The publishing build resolves the available upstream asset.

For first-party protocol helpers, add or update Node tests under [`dashboard/tests/`](dashboard/tests).

## Validate before submitting

Run the following commands from the repository root. Replace `OWNER/REPO` with the Extensions repository you want the catalog to reference.

```sh
python -m pip install -r config/testing/requirements.txt
python tools/catalog/generate_catalog.py --repository OWNER/REPO --ref master --output build/catalog.json
python -B -m unittest discover -s tools/catalog/tests
python -B -m unittest discover -s blueprints/tests -t blueprints
python -m tools.blueprints.run_coverage
npm ci --prefix dashboard
node tools/dashboard/run_coverage.mjs
```

Coverage gates live in [`config/testing/coverage_thresholds.json`](config/testing/coverage_thresholds.json) and [`config/testing/dashboard_coverage_thresholds.json`](config/testing/dashboard_coverage_thresholds.json). Pull requests run the same checks and post a coverage comment on same-repository PRs.

Preview device matches in Hub under **Catalog source → Paste JSON**, or after `dev` Pages publish under **Paste URL** with:

`https://viys.github.io/sonoff-device-hub-extensions/preview/catalog.json`

The Hub official source remains:

`https://viys.github.io/sonoff-device-hub-extensions/catalog.json`

For shared catalog changes, update Hub's canonical `catalog.schema.json` and `catalog_contract.py`, then sync both files into `tools/catalog/` here. [Check catalog contract](.github/workflows/catalog-check.yml) compares both files and runs the catalog tests.

## Publishing after merge

1. Merge the change into `dev`. CI publishes/refreshes `/preview/catalog.json` as part of the dual-path Pages assemble.
2. In Hub, switch catalog source to the preview URL above and verify matches and installs.
3. With release approval, push a new `vX.Y.Z` tag on the validated `dev` tip. [Release tagged catalog](.github/workflows/release.yml) rechecks the tag and both branches after CI, fast-forwards `master`, then starts Pages. Verify the separate Pages run. If only publication fails, rerun Pages on `master` without moving the tag.

The [GitHub Pages publishing workflow](.github/workflows/publish-catalog.yml) always assembles both trees so production and preview do not overwrite each other.
