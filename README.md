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
| `dashboard/catalog.yaml` | Card metadata under the `sonoff` and `upstream` groups |
| `dashboard/sonoff/` | First-party JS modules. Each module declares its version on the first line |
| `tools/catalog/` | Catalog generator, shared contract, and catalog tests |
| `tools/blueprints/` | Offline blueprint runner and coverage checks |

## Catalog builds

GitHub Actions builds the official catalog from `master` and deploys it to
GitHub Pages with the verified Quirk scripts. It also checks published versions
of curated third-party cards on a schedule.

Run the generator from a local checkout to preview the working tree. That preview
does not contact GitHub. The Pages workflow does, because it passes
`--published-url`.

From this repository's root:

```sh
python -m pip install PyYAML jsonschema
python tools/catalog/generate_catalog.py --repository viys/sonoff-device-hub-extensions --ref master --output build/catalog.json
```

The preview is written to `build/catalog.json`. Quirk entries contain `version`
and `download_url` only.

Use `--previous <catalog.json>` to reuse verified third-party Release metadata
when an upstream lookup fails. [Hub preview setup](https://github.com/viys/sonoff-device-hub#preview-a-local-catalog)

## Deploy and roll back

The catalog protocol is `schema_version` 1. Nothing here has had an official
release, so the generator does not keep an older catalog or an older card path.
The Pages workflow publishes one file, `/catalog.json`, and the Quirk scripts it
references. The first publication is revision 1. A Pages catalog with a higher
schema is left in place; that build fails instead of publishing schema 1.

1. Run **Publish catalog to GitHub Pages** with `initialize` when
   `/catalog.json` does not exist yet.
2. Check `https://viys.github.io/sonoff-device-hub-extensions/catalog.json`:
   schema 1, device IDs, and the blueprint, Quirk, and card links.
3. An unchanged build sets `changed=false` and does not upload Pages. A real
   content change increments `revision` and then deploys. If generation or the
   master check fails, the workflow stops before upload, so the current site
   remains in place.
4. To undo a bad snapshot, run the same workflow with `rollback` enabled.
   It republishes `catalog.previous.json` at the next revision. A missing
   snapshot, a newer snapshot, or a different schema fails the job and does not
   replace the published files.

## License

[Apache License 2.0](LICENSE). Third-party code retains its original license.
