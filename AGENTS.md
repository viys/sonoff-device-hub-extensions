# AGENTS.md — SONOFF Device Hub Extensions

## Scope

This repository contains maintained SONOFF extension content and the curated remote registry for SONOFF extensions. It does not contain the Home Assistant application or generic installer implementation.

## Architectural constraints

- Maintain two project repositories: [application](https://github.com/viys/sonoff-device-hub) and [extensions](https://github.com/viys/sonoff-device-hub-extensions). Do not split the registry or create additional project repositories without approval.
- SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.
- Application releases, extension releases and remote catalog refreshes are independent. The canonical catalog lives in the extensions repository; never require an application upgrade merely to discover a new compatible extension.
- External SONOFF contributions require maintainer review, rights and provenance checks; preserve original authorship. No public extension intake.
- Migrate selected existing blueprints only after checking permissions, provenance and compatibility. Do not depend on the old home-assistant-blueprints repository at runtime.
- Never imply official SONOFF endorsement or Marketplace approval before confirmation.

## Development workflow

- Read the current [PLAN.md](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md) before changing architecture. Respect explicit user decisions; treat proposed paths, APIs, versions and schedules as RFCs.
- Current phase: C1–C4 reported implemented; v0.8 revision pending explicit R1–R6 authorization. No production catalog or release.
- MVP 1.0 is limited to maintained blueprints, ZHA quirks and device panels (first: ZBL Weekly Schedule), plus necessary device metadata/catalog and validation. Z2M converters, cards, packs, presets, tools and firmware remain long-term planning-only; general SDK, custom sources and public community intake are outside the product target; no scaffolding or implementation. Core remains modular and data-driven; canonical schema in application repository.
- C1 blueprint metadata only; C2 blueprint implementation, C3 Quirk, C4 ZBL panel each separately authorized after prior evidence. No releases, tags, migration or real device writes without relevant authorization. Stop at each phase report.
- Research official documentation and actual upstream code. Record repository, commit SHA, file path, evidence, license and limitations in research notes. Separate verified facts, proposals and open questions.
- Keep changes focused. Do not silently change architecture, dependencies, licenses, public APIs or supported versions. Ask for a decision when a consequential tradeoff is unresolved.
- Do not copy upstream code without license and attribution review. Never commit credentials, tokens, private device data or local reference clones.
- Run relevant tests and checks when available; report exact commands and results, including checks not run. Do not claim untested compatibility.
- Do not publish releases, submit upstream PRs, or make destructive changes without explicit authorization.

## Security

- Enforce authorization on the backend, not only in the UI. Require administrator confirmation for installation, removal and risky device writes.
- Use typed installers, validated manifests, trusted catalog metadata and pinned artifacts with SHA-256. No arbitrary shell commands from manifests.
- Guard downloads and archives against SSRF, unsafe redirects, path traversal, symlinks, excessive sizes and timeouts.
- Preserve user-owned files and automation references; plan conflicts, backups, rollback and restart verification.
- Python and JavaScript extensions are not sandboxed by a manifest. Do not enable unattended executable-code updates by default.
- CI must use least privilege and must not execute unreviewed community code with write credentials.

## Extension-specific instructions

- Keep catalog metadata in `registry/`, device descriptions in `devices/`, and maintained source code in `extensions/` when those directories are introduced.
- Prefer one implementation per reusable extension; associate multiple devices through metadata instead of copying code.
- Use the application repository's versioned canonical schema. Do not invent a divergent schema here.
- Give each extension a stable ID, independent version, provenance, license and compatibility metadata; artifact metadata applies to installable artifacts, not dependency-only device packs. Do not guess supported models or firmware ranges.
- Publish validated version-pinned artifacts before referencing them in the generated index. Do not use an ambiguous repository-wide latest release as an extension version.
- Separate maintained entries and revocations. Review publisher identity and source ownership; never equate directory inclusion with code safety.
- Keep index generation deterministic. Validate references, uniqueness, hashes, dependencies and compatibility; protect the last valid index.
- Do not import third-party source merely for catalog inclusion. Preserve original ownership and licenses.
- For migrated SONOFF content, document source revision and migration rationale. Device protocol changes require device-specific tests; do not assume identical behavior across models or firmware.
- Do not publish an empty or mock catalog as production-ready. Do not add real firmware artifacts until distribution rights and OTA safety are confirmed.

## Definition of done

Changes include appropriate validation, source and license records, and clear compatibility limits. Catalog changes must not require a new application release for an already supported schema/type.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.

## v0.8 governing design — 2026-12-03

[Application PLAN](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md), [product design](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/v0.8-product-design.md) and [revision contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/v0.8-revision-contract.md) supersede conflicting historical requirements. Hub is management-only, device-first UI; Panel runs independently. One current PR per Quirk script, full approved Commit SHA revision instead of SemVer; content hash and ordered publication determine update, no manual duplicate source or update category. Blueprint/Panel retain SemVer. Existing C1–C4 code/fixtures preserved. See [extension revision contract](https://github.com/viys/sonoff-device-hub-extensions/blob/poc/p0-c2-c4/docs/poc/v0.8-extension-contract.md). Historical C1–C4 instructions are evidence, not renewed authorization. No business implementation or release authorized.
