# Contributing to SONOFF Device Hub Extensions

English · [简体中文](docs/CONTRIBUTING.zh-CN.md)

This repository maintains device and extension data. [SONOFF Device Hub](https://github.com/viys/sonoff-device-hub) maintains the Home Assistant integration and the shared catalog contract. Include the extension definition, device references, and relevant tests in the same change.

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

## Validate before submitting

Run the following commands from the repository root. Replace `OWNER/REPO` with the Extensions repository you want the catalog to reference. Generate the catalog and run the catalog tests for catalog changes. Run the Blueprint tests whenever the change affects a Blueprint.

```sh
python -m pip install PyYAML jsonschema
python tools/catalog/generate_catalog.py --repository OWNER/REPO --ref master --output build/catalog.json
python -B -m unittest discover -s tools/catalog/tests
python -B -m unittest discover -s blueprints/tests -t blueprints
```

Preview device matches in Hub under **Catalog source → Paste JSON**. To test first-party assets on a branch, generate the catalog with `--repository` and `--ref` pointing to a pushed branch that Home Assistant can reach. Record which checks passed offline, in Home Assistant, and on physical devices.

For shared catalog changes, update Hub's canonical `catalog.schema.json` and `catalog_contract.py`, then sync both files into `tools/catalog/` here. [Check catalog contract](.github/workflows/catalog-check.yml) compares both files and runs the catalog tests.

## Publishing after merge

The [GitHub Pages publishing workflow](.github/workflows/publish-catalog.yml) is in the repository. Steps for the first publication, production verification, and rollback will follow once the workflow is finalized. During contribution, use the local preview and validation commands above.
