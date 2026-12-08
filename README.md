# SONOFF Device Hub Extensions

Maintained SONOFF device extensions and the curated registry for SONOFF Device Hub.

This is the monorepo for maintained SONOFF device extensions and the curated registry consumed by [SONOFF Device Hub](https://github.com/viys/sonoff-device-hub). The application is distributed separately.

## Repository layout

```text
blueprints/                        # Blueprint sources (flat SONOFF automation path)
  automation/sonoff/*.yaml         # One YAML per curated blueprint
  tests/test_<stem>.py             # One-to-one dedicated test per stem
quirks/                            # ZHA quirk source and upstream metadata
  sonoff/<quirk-id>/SOURCE.json    # Stable extension ID and upstream source location
  sonoff/<quirk-id>/quirk.py        # Vendored quirk source
devices/                           # Device matching metadata (one JSON per model)
registry/                          # Generated-only output — do NOT hand-edit
  index.json                       # Produced by scripts/generate_manifests.py
scripts/                           # Catalog generation and validation tools
docs/                              # Developer and user documentation
```

> **`registry/index.json` is generated output.** Assemble with `scripts/generate_manifests.py`, then validate via `scripts/prepare_registry.py` / Hub schema. Manual edits will be overwritten.
>
> **Catalog:** `registry/index.json` lists the catalog revision and device IDs. The corresponding `devices/*.json` files associate each device with Blueprint YAML paths and Quirk directories. Hub resolves those paths from its configured **extensions repository + git ref** (default `viys/sonoff-device-hub-extensions` @ `master`). Change Hub options to test another branch or fork.
>
> **Quirk checks:** [Quirk upstream match](.github/workflows/quirk-monitor.yml) compares each vendored `quirk.py` against the upstream source referenced by `SOURCE.json`. Quirk changes require maintainer approval before publication.

## Distribution

Extensions will have independent versions and release artifacts. The application will refresh the remote catalog at runtime, so new compatible extensions and catalog updates do not require an application release. Catalog publication must follow artifact availability and validation.

## Contributions

Contributions for SONOFF devices may be reviewed by maintainers; preserve source ownership and licensing. No public extension marketplace or custom repository intake is planned.

## Development

See [AGENTS.md](AGENTS.md) for development conventions.

- From `blueprints/`, run `python -B -m unittest discover -s tests` with PyYAML and Jinja2 installed.
- From the repository root, run `python -B scripts/prepare_registry.py registry/index.json` with the Hub checkout beside this repository and `jsonschema` installed.

## License and affiliation

See [LICENSE](LICENSE). Third-party artifacts retain their respective licenses. Brand usage and official affiliation remain subject to confirmation.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.
