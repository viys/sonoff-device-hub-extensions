# SONOFF Device Hub Extensions

This repository maintains the extension files, upstream sources, and device
matching data used by SONOFF Device Hub. The Hub integration uses the generated
catalog to show compatible extensions and available updates in Home Assistant.
[SONOFF Device Hub](https://github.com/viys/sonoff-device-hub)

## Repository layout

| Path | Contents |
| --- | --- |
| `devices/catalog.yaml` | Supported models, integration match rules, and extension references |
| `blueprints/` | Home Assistant automation Blueprints with version comments in their YAML |
| `quirks/catalog.yaml` | ZHA Quirk sources pinned to reviewed upstream commits |
| `dashboard/local.yaml` | First-party Dashboard card metadata. Each JS module declares its version in a header comment |
| `dashboard/upstream.yaml` | Curated third-party card repositories, Release assets, and supported integrations |
| `scripts/generate_catalog.py` | Builds and validates the combined catalog |

## Catalog builds

GitHub Actions builds the official catalog from `master` and deploys it to
GitHub Pages with the verified Quirk scripts. It also checks published versions
of curated third-party cards on a schedule.

Run the same generator from a local checkout to preview a fork in Hub.
Local generation reads public upstream sources and needs no fork workflow.

```sh
python -m pip install PyYAML jsonschema
python scripts/generate_catalog.py --output build/catalog.json
```

Use `--previous <catalog.json>` to reuse verified third-party Release metadata
when an upstream lookup fails. [Hub preview setup](https://github.com/viys/sonoff-device-hub#preview-a-local-catalog)

## License

[Apache License 2.0](LICENSE). Third-party code retains its original license.
