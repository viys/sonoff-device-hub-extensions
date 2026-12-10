# SONOFF Device Hub Extensions

English · [简体中文](docs/README.zh-CN.md)

This repository maintains the device matching rules, automation Blueprints, ZHA Quirk sources, and Dashboard cards used by [SONOFF Device Hub](https://github.com/viys/sonoff-device-hub). Hub reads the generated catalog to show extensions and available updates in Home Assistant.

- [Contributing guide](CONTRIBUTING.md) explains how to add or change a device or extension and validate it locally.

## Repository layout

| Path | Contents |
| --- | --- |
| `devices/catalog.yaml` | Model matching rules and extension IDs |
| `blueprints/automation/sonoff/` | Versioned Home Assistant automation Blueprints |
| `quirks/catalog.yaml` | Quirk sources pinned to upstream commits |
| `dashboard/catalog.yaml` | First-party cards and curated upstream sources |
| `dashboard/sonoff/` | First-party Dashboard card modules |
| `tools/catalog/` | Catalog generator, shared contract files from Hub, and tests |
| `tools/blueprints/` | Offline Blueprint runner and coverage tools |

## Preview the catalog

Run these commands from the repository root. Replace `OWNER/REPO` with the Extensions repository you want the catalog to reference.

```sh
python -m pip install PyYAML jsonschema
python tools/catalog/generate_catalog.py --repository OWNER/REPO --ref master --output build/catalog.json
```

The command generates a schema 1 preview from the working tree without contacting GitHub. In Hub, choose **More actions → Catalog source → Paste JSON** and paste the file. The preview can show matches before assets are published. Generated first-party URLs use the supplied repository and ref, and the offline build leaves third-party card download URLs unresolved.

## Catalog publishing workflow

The repository contains a [catalog contract check](.github/workflows/catalog-check.yml) and a [GitHub Pages publishing workflow](.github/workflows/publish-catalog.yml) for `/catalog.json` and the Quirk scripts it references. The maintainer procedure for first publication, production checks, and rollback will be documented once the workflow is finalized.

## License

[Apache License 2.0](LICENSE). Third-party code retains its original license.
