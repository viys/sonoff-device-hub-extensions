# Extension authoring and repository structure

2026-12-02 | Proposed. Canonical contract: [registry protocol RFC](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/registry-protocol.md). Do not duplicate the schema here.

## MVP boundary

MVP 1.0 is limited to maintained blueprints, ZHA quirks and device panels (first: ZBL Weekly Schedule), plus necessary device metadata/catalog and validation. Z2M converters, cards, packs, presets, tools and firmware remain long-term planning-only; general SDK, custom sources and public community intake are outside the product target; no scaffolding or implementation. Core remains modular and data-driven; canonical schema in application repository.

Only create directories as corresponding phases are authorized. Long-term layout below is not a checklist.

## Source organization

```text
registry/
  publishers/
  first-party/
  revocations/
  index.json                 # generated, not hand-edited
devices/
  <catalog-device-id>/device.json
extensions/
  blueprints/<extension-id>/
  zha-quirks/<extension-id>/
  z2m-converters/<extension-id>/
  panels/<extension-id>/
  cards/<extension-id>/
  device-packs/<extension-id>/
  presets/<extension-id>/
  tools/<extension-id>/
shared/
schemas/                    # pinned reference or generated copy only
scripts/
tests/
docs/
.github/workflows/
```

This is a future layout, not a requirement to create empty directories. PLAN's devices.json can be a derived export if needed; initial client consumes only the self-contained index. Device records associate many devices with one implementation; do not duplicate source. Firmware distribution remains gated by rights and OTA safety.

## Authoring contracts

| Source item | Responsibility |
|---|---|
| Publisher metadata | Stable namespace and ownership/provenance |
| Device metadata | Marketing display identity and explicit integration-specific raw matching rules |
| Extension manifest | Stable publisher.slug ID, type, license, scope, device associations, repository |
| Release metadata | Independent SemVer, channel, commit/tag, compatibility, dependencies, versioned artifact URL/hash/size |
| Revocation | Exact affected version or digest, reason, timestamp |

Source file names and JSON layout remain RFC; the generator must normalize to the canonical application schema. Extensions cannot supply arbitrary install commands/paths. Do not use wildcard model matching without explicit approved rule. Device firmware and HA/library versions have separate schemes. Unknown values are not evidence of compatibility. A device pack is dependencies only, not executable artifact.

After C1 authorization, initial schema/metadata fixtures cover one source, stable channel, empty dependencies and blueprint only. C2 is separately authorized. Initial blueprint fixture is a single automation-domain YAML with inert test behavior, generated from original test content; no real firmware, real device data or copied existing blueprint code. C3 extends only Quirk metadata and artifacts after authorization; C4 extends only panel metadata and artifacts after authorization. Other types remain planning-only. ZBL panel uses a narrow versioned interface, not a general SDK or core private DOM. Review actual source, license, protocol, device signature/firmware and group activation semantics first. Reading that activates a group is a mutation requiring consent. Save requires read-back verification; no silent retries or false success. Downloaded executable activation is policy/trust gated. Shared code bundled at build time.

## Validation

Do not build a dependency solver, SDK, multi-source merge or general manifest generator during C1 unless explicitly required by approved fixture scope. Check canonical schema at pinned commit, uniqueness, publisher ownership, device references, dependency constraints/cycles, release ID/version, raw artifact hash and size, safe filenames, allowed type and license/provenance. Strictly reject malformed YAML for blueprint PoC; no automatic automation execution. Validate exact device protocol and firmware ranges before real device support claims. Maintain migration provenance for old blueprint repository and preserve old user links; do not depend on it at runtime.

External SONOFF contributions require review and licensing; preserve provenance. Catalog review does not establish code safety or official endorsement. No public intake workflow is planned.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.

## v0.8 governing design — 2026-12-03

[Application PLAN](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md), [product design](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/v0.8-product-design.md) and [revision contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/v0.8-revision-contract.md) supersede conflicting historical requirements. Hub is management-only, device-first UI; Panel runs independently. One current PR per Quirk script, full approved Commit SHA revision instead of SemVer; content hash and ordered publication determine update, no manual duplicate source or update category. Blueprint/Panel retain SemVer. Existing C1–C4 code/fixtures preserved. See [extension revision contract](https://github.com/viys/sonoff-device-hub-extensions/blob/poc/p0-c2-c4/docs/poc/v0.8-extension-contract.md). Historical C1–C4 instructions are evidence, not renewed authorization. No business implementation or release authorized.
