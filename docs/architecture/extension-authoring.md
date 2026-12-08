# Extension authoring and repository structure

Hub owns the catalog schema. See [catalog validation](catalog-publication.md) for the current commands.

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
  sonoff/<quirk-id>/SOURCE.json  # extension ID and upstream source locator
  sonoff/<quirk-id>/quirk.py    # vendored installable script
devices/*.json                 # match rules, Blueprint paths, and Quirk directories
registry/index.json            # generated-only: { revision, devices[] }
scripts/
  generate_manifests.py        # devices/*.json -> catalog wire JSON
  prepare_registry.py          # Hub v3 schema validation
  check_quirk_pr_match.py      # compare vendored scripts with upstream
.github/workflows/
  quirk-monitor.yml            # upstream comparison workflow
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

Keep YAML under `blueprints/automation/sonoff/`. Add its relative path, including the `.yaml` suffix, to the `blueprints` array of each applicable device. Hub uses the Blueprint name in the YAML and can derive a display name from the filename.

Hub resolves Blueprint paths through the configured Extensions repository and ref. The catalog lists source YAML paths.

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

## Validation

- For Blueprints, check YAML, input references, and template behavior. See the [development commands](../../README.md#development).
- For Quirks, compare the vendored script with upstream and verify the supported device fingerprint before stating compatibility.
- For device records, check local references and validate the generated index with the Hub schema. [Catalog generation and validation](catalog-publication.md)
- Preserve contribution provenance and licenses. Use simulated devices for unattended tests.
