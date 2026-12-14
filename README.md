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
| `dashboard/tests/` | Node tests for first-party card protocol helpers |
| `tools/catalog/` | Catalog generator, shared contract files from Hub, and tests |
| `tools/blueprints/` | Offline Blueprint runner and coverage tools |
| `tools/dashboard/` | Dashboard JS coverage runner |
| `config/testing/` | Coverage thresholds and Python test requirements |

## Branches and catalog URLs

| Branch | Role |
| --- | --- |
| `dev` | Default development branch; refreshes preview Pages |
| `master` | Production branch; refreshes official Pages |

| URL | Use in Hub |
| --- | --- |
| `https://viys.github.io/sonoff-device-hub-extensions/catalog.json` | Official catalog source |
| `https://viys.github.io/sonoff-device-hub-extensions/preview/catalog.json` | Paste URL for pre-release validation |

## Preview the catalog

Run these commands from the repository root. Replace `OWNER/REPO` with the Extensions repository you want the catalog to reference.

```sh
python -m pip install -r config/testing/requirements.txt
python tools/catalog/generate_catalog.py --repository OWNER/REPO --ref master --output build/catalog.json
```

The command generates a schema 1 preview from the working tree without contacting GitHub. In Hub, choose **More actions → Catalog source → Paste JSON** and paste the file, or after Pages publish use **Paste URL** with the preview address above.

## CI and coverage

Push and pull-request workflows share [`.github/workflows/checks.yml`](.github/workflows/checks.yml): Blueprint validation, unit tests, simulated YAML coverage, Dashboard JS coverage, and the catalog contract. Same-repository PRs receive a coverage bot comment. Fork PRs run checks without writing comments.

## Catalog publishing workflow

After validating the preview in Hub, push a new stable tag such as `v0.0.1` on the current `dev` tip. The [tag workflow](.github/workflows/release.yml) runs the shared checks, fast-forwards `master` to that exact commit, and starts Pages publishing. Keep Squash merges for feature PRs into `dev`. A separate Squash merge into `master` would fork the history.

The [GitHub Pages publishing workflow](.github/workflows/publish-catalog.yml) assembles both production (`master`) and preview (`dev`) trees into one site so the two paths do not overwrite each other.

## License

[Apache License 2.0](LICENSE). Third-party code retains its original license.
