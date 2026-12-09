# AGENTS.md — SONOFF Device Hub Extensions

## Repository

- Owns Blueprints (`blueprints/`), Quirks (`quirks/`), Dashboard cards (`dashboard/`), devices (`devices/`), and `registry/index.json`. Hub owns the integration, catalog client, and shared schema.
- Keep README current for layout, usage, and validation commands.

## Layout

```text
blueprints/automation/sonoff/*.yaml + tests/test_<stem>.py
quirks/sonoff/<id>/{SOURCE.json,quirk.py}
dashboard/upstream/<id>.json | dashboard/local/<id>/{card.json,<tag>/*.js} + tests/
devices/*.json → registry/index.json (device IDs and extension versions)
scripts/{generate_manifests,prepare_registry,check_quirk_pr_match}.py
```

Device `blueprints` / `quirks` / `dashboard` are paths. Hub expands `upstream|local/<card-id>`. Cards declare integrations; MQTT matches `model_id`, ZHA matches `model`.

## Dashboard cards

- Upstream identity JSON in `dashboard/upstream/<id>.json` (`repository` required). Hub follows that repo’s **latest GitHub Release** asset at install time; do **not** pin `tag`/`sha256` in the catalog.
- Local tip modules: `dashboard/local/<id>/card.json` (no `repository`) + `dashboard/local/<id>/<asset>.js` (default asset `{id}.js`). Hub fetches from the configured Extensions ref; digests are computed on download.
- Device refs: `upstream/<id>` or `local/<id>`. Optional `element` / `asset`. Rare blocklists: `blocked_tags` / `blocked_sha256`.
- Upstream contributors must publish a GitHub Release with the JS asset. Branch+commit distribution is not supported.

## Blueprints

Store curated automation YAML under `blueprints/automation/sonoff/`. Add the relative `.yaml` path to each applicable device's `blueprints` array. Keep one dedicated test per stem under `blueprints/tests/`.

## Quirks

- Hub installs `quirks/<publisher>/<id>/quirk.py` by content SHA-256. Never fetch upstream PR tips at runtime.
- `SOURCE.json` upstream is either `{repository,pr,path}` or `{repository,ref,path}` — not both.
- Update: copy upstream, sync SOURCE, and bump the directory's version in `registry/index.json` under `quirks`. Run `python scripts/check_quirk_pr_match.py` before committing. CI: `quirk-monitor.yml`.

## Catalog

From Extensions root (Hub checkout beside this repo; needs `jsonschema`):

```sh
python scripts/generate_manifests.py --revision <N> --output registry/index.json
python scripts/prepare_registry.py registry/index.json
```

The generator preserves the Quirk versions maintained in the checked-in index.

Pre-release: keep or reuse revision `1` when rewriting catalog content in place. After first public publish, bump revision on content changes. Optional `--previous <resolved.json>` rejects identity edits / withdrawal reversals. Dashboard tests: `python -B -m unittest discover -s dashboard/tests`.

## Changes

- Smallest fix; reuse before adding helpers; comment important steps. Preserve licenses and Quirk provenance.
- Explicit approval for releases, production catalog changes, destructive ops, or real-device writes.

## Tests and CI

- Name tests by behavior; Blueprint tests match YAML stems. Keep coverage when moving tests; update discovery/CI together.
- One check set for push/PR/manual. Quirk compare stays read-only. Use `gh workflow run` / `gh run watch --exit-status` / `gh pr checks --watch`; report what passed vs unverified.
