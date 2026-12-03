# Extensions-side PoC plan

2026-12-02 | Confirmed MVP scope; no code or tests executed in this repository. Follow [application PoC](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/implementation-plan.md). B-local and B-market.1/.2 accepted; BM04–08 reported PASS. Await separate R1–R6 authorization.

| Work ID | Companion app task | Deliverable / acceptance |
|---|---|---|
| E01 | C01 | Pin approved canonical blueprint-only schema subset; fixture metadata validates in both repositories; one source, stable channel, empty dependencies; synthetic namespace and devices clearly test-only |
| E02 | C02/C03 | Two catalog fixtures, compatible and unknown device rules, malformed/duplicate/old/revoked variants; app handles correctly |
| E03 | C04 | Two independent synthetic blueprint versions and hashes; unchanged app discovers update; no repo-wide latest selection |
| E04 | C05 | Validate deterministic generation and source isolation; failure leaves previous valid fixture |
| E05 | C06–C10 | Only after C1 PASS and separate C2 authorization/policy and adapter gate: inert automation blueprint with stable identity, compatible update and deliberately invalid test variant; verify install, backup, rollback, reference protection |
| E06 | future release test | Later separately authorized release test: simulate concurrent publication, failed build and unavailable artifact; no catalog pointer to missing asset |

Use local fixture/mocked transport first. Remote fixture publication only after explicit approval, separate test channel/path, no production catalog. During C1 no real hardware mutations, existing blueprint migration, executable quirk/converter/panel or community intake. Authorized read-only inventory may follow synthetic tests. Do not run automation automatically. Preserve fixture provenance and actual pass/fail evidence; record versions, checks and unrun tests. Any invalid publication, unexpected device write or user-file loss blocks progression.

## Later MVP gates (not authorized)

- E07 / C2 real blueprint: migrate one authorized verified remote-temperature automation blueprint after synthetic pass; record origin/license and preserve old links; real import/update/reference tests.
- E08 / C3 Quirk: select one authorized driver; pin source, compatible signature and firmware; verify existing paired device after restart, conflicts, update/remove/recovery. No arbitrary script execution or silent YAML edits.
- E09 / C4 ZBL panel: inspect existing editor and protocol/rights; verify group/day limits and whether reads activate groups. Narrow panel contract, explicit device-bound consent for mutations, read-back and partial failure tests on approved test device. Independent artifact update subject to policy/trust gate. No general SDK.
- E10 / MVP: verify all three real features and independent updates with application; security, regression, publication evidence. Other types remain planning-only. Stop at each phase; no release or production operation without approval.

No tags, workflows, manifests or runtime directories created in this phase.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.

## v0.8 governing design — 2026-12-03

[Application PLAN](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md), [product design](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/v0.8-product-design.md) and [revision contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/v0.8-revision-contract.md) supersede conflicting historical requirements. Hub is management-only, device-first UI; Panel runs independently. One current PR per Quirk script, full approved Commit SHA revision instead of SemVer; content hash and ordered publication determine update, no manual duplicate source or update category. Blueprint/Panel retain SemVer. Existing C1–C4 code/fixtures preserved. See [extension revision contract](https://github.com/viys/sonoff-device-hub-extensions/blob/poc/p0-c2-c4/docs/poc/v0.8-extension-contract.md). Historical C1–C4 instructions are evidence, not renewed authorization. No business implementation or release authorized.
