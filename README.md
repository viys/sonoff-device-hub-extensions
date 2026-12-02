# SONOFF Device Hub Extensions

SONOFF device extensions and the community extension registry for SONOFF Device Hub.

> **Project status:** B-local and B-market.1 owner accepted on application side. Extensions implementation not started; no installable catalog published.

This repository is the planned home for maintained SONOFF device extensions and the remote catalog consumed by [SONOFF Device Hub](https://github.com/viys/sonoff-device-hub). The application is distributed separately.

## MVP 1.0 and future planning

MVP 1.0 is limited to maintained blueprints, ZHA quirks and device panels (first: ZBL Weekly Schedule), plus necessary device metadata/catalog and validation. Z2M converters, cards, packs, presets, tools, firmware, general SDK, custom sources and public community intake remain planning-only; no scaffolding or implementation. Core remains vendor-neutral; canonical schema in application repository.

- ZHA quirks and Zigbee2MQTT external converters
- Home Assistant blueprints
- Device panels and dashboard cards
- Device packs, configuration presets and diagnostic tools
- Device metadata, compatibility information and extension registry

## Repository layout

Proposed layout; directories will be introduced as implementation requires them.

```text
registry/       # Catalog metadata, community entries and revocations
devices/        # Device metadata and extension associations
extensions/     # Maintained extension source code
shared/         # Reusable components and protocols
schemas/        # Version-pinned application schema references
scripts/        # Validation, builds and catalog generation
tests/          # Extension and catalog tests
docs/           # Developer and user documentation
```

## Distribution

Extensions will have independent versions and release artifacts. The application will refresh the remote catalog at runtime, so new compatible extensions and catalog updates do not require an application release. Catalog publication must follow artifact availability and validation.

## Community extensions

Community authors will retain their own repositories and release artifacts. The planned submission process adds validated metadata under `registry/community/`, rather than copying source code. Extensions may support any brand. Submission rules and schema are not finalized; catalog inclusion is not a security guarantee.

## Development

Read the [project plan](https://github.com/viys/sonoff-device-hub/blob/3e26ae8c7f16fcb12812447ea51350bec497f029/PLAN.md) and [AGENTS.md](AGENTS.md) before contributing. See [architecture](docs/architecture/README.md) and [extension-side PoC](docs/poc/implementation-plan.md). This repository remains documentation-only until the owner approves C1 after B-market acceptance or explicit distribution-risk acceptance. See [PLAN](PLAN.md). Existing blueprints will be selectively migrated after compatibility and licensing checks, not used as a runtime dependency.

## License and affiliation

See [LICENSE](LICENSE). Third-party artifacts retain their respective licenses. Brand usage and official affiliation remain subject to confirmation.
