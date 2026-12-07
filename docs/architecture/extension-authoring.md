# Extension authoring and repository structure

2026-12-02 | Proposed. Canonical contract: [registry protocol RFC](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/registry-protocol.md). Do not duplicate the schema here.

## MVP boundary

MVP 1.0 is limited to maintained blueprints, ZHA quirks and device panels (first: ZBL Weekly Schedule), plus necessary device metadata/catalog and validation. Z2M converters, cards, packs, presets, tools and firmware remain long-term planning-only; general SDK, custom sources and public community intake are outside the product target; no scaffolding or implementation. Core remains modular and data-driven; canonical schema in application repository.

Only create directories as corresponding phases are authorized. Long-term layout below is not a checklist.

## Active monorepo layout (current)

Active authoring roots are type-separated. Do **not** author under retired paths `candidates/` or `reviewed-sources/`.

```text
blueprints/
  automation/sonoff/*.yaml     # flat SONOFF blueprint stems only
  tests/test_<stem>.py         # 1:1 dedicated test per stem
quirks/
  sonoff/<quirk-id>/SOURCE.json  # pointer-only pin (PR + digests); not listed in catalog
panels/                        # independent panel components
devices/*.json                 # match rules + blueprints[] stems + quirks[] dirs
registry/index.json            # generated-only: { revision, devices[] }
scripts/
  generate_manifests.py        # devices/*.json -> catalog wire JSON
  prepare_registry.py          # Hub v3 schema validation
  check_quirk_updates.py       # CI quirk digest monitor
.github/workflows/
  quirk-monitor.yml            # scheduled/manual PR digest watch
```

`registry/index.json` is generated-only and slim: `{ revision, devices: [id, ...] }`. Full device records live only in `devices/<id>.json`. `blueprints` entries are paths under `blueprints/` (e.g. `automation/sonoff/door_window_link_tp_wgzba.yaml`); `quirks` entries are dirs under `quirks/` (e.g. `sonoff/tp_wgzba` → `SOURCE.json`). Hub fetches the index, then each device JSON, and prepends `blueprints/` or `quirks/` when resolving URLs. MQTT match rules use `model_id`; ZHA rules use `model`.

## Blueprint migration scope

Only these four curated blueprints are in the monorepo (migrated from `viys/home-assistant-blueprints`):

| Stem | Display name | Catalog devices |
|---|---|---|
| `door_window_link_tp_wgzba` | Link Door and Window Sensors to TP-WGZBA | TP-WGZBA |
| `trv_target_temperature_link_tp_wgzba` | Link TP-WGZBA Target Temperature to TRVs | TP-WGZBA, TRVZB, TRV-ZBL, TRV-ZBT |
| `remote_source_link_snzb02dr2` | Sync Remote Sensor to SNZB-02DR2 | SNZB-02DR2 |
| `remote_temperature_average_link_sonoff_thermostatic` | Sync Average Temperature to SONOFF Thermostatic Devices | TP-WGZBA, TRVZB, TRV-ZBL, TRV-ZBT |

Keep YAML under the flat path `blueprints/automation/sonoff/`. Keep each stem listed on the relevant `devices/*.json` `blueprints` arrays (aligned with models in the YAML). Display names come from the YAML / UI humanization of the stem; there is no separate blueprint manifest table in the catalog.

Blueprints are **repo-path based**: catalog stores only stems; Hub fetches `blueprints/automation/sonoff/{stem}.yaml` via `extensions_repository` + `extensions_ref` and hashes live bytes for install/update. No SemVer, no GitHub Release assets, no per-blueprint digest in the catalog.

## Quirk policy (vendored script + upstream match CLI)

**Authority for Hub install/update:** `quirks/<publisher>/<id>/quirk.py` in this monorepo. Hub fetches that path via `extensions_repository` + `extensions_ref` and uses the **content SHA-256** as the installed version (same model as blueprints). Upstream PR tips are never downloaded by Hub at runtime.

**SOURCE.json** is CLI/docs metadata only. `upstream` is mutually exclusive:

- Open PR: `{ "repository", "pr", "path" }` → compare to `refs/pull/<pr>/head/<path>`
- Merged: `{ "repository", "ref", "path" }` → compare to `<ref>/<path>` (e.g. `master`)

Do not set both `pr` and `ref`.

**Maintainer update flow:**

1. Copy upstream bytes into `quirk.py`
2. Keep `SOURCE.json` `upstream` in sync (switch `pr` → `ref` after merge)
3. Run `python scripts/check_quirk_pr_match.py` (must exit 0)
4. Commit and push; users see Hub **Update** when the live `quirk.py` digest differs from their journal

CI (`.github/workflows/quirk-monitor.yml`) runs the same CLI on quirk path changes, PRs, schedule, and `workflow_dispatch`. Mismatch fails the job; it does not open candidate issues or mutate catalog metadata.

## Authoring contracts

| Source item | Responsibility |
|---|---|
| Publisher metadata | Stable namespace and ownership/provenance |
| Device metadata | Display identity, match rules, blueprint stems, quirk dirs |
| Quirk `quirk.py` | Vendored script Hub installs; content SHA is version |
| Quirk SOURCE.json | Upstream locator for CLI match only |
| Catalog snapshot | Monotonic revision + devices[] only |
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
