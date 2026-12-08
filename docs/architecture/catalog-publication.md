# Catalog generation and validation

Extensions publishes a catalog index containing a revision and device IDs. Hub reads each matching record in `devices/` and uses that record to locate the Blueprint YAML and Quirk directories in the configured repository and ref.

## Generate and validate

Keep a Hub checkout beside this repository and install `jsonschema` in the validation environment. Run both commands from the Extensions repository root.

```sh
python scripts/generate_manifests.py --revision <N> --output registry/index.json
python scripts/prepare_registry.py registry/index.json
```

Use a higher revision when catalog contents change. The generator checks local Blueprint and Quirk references. The validator checks the generated index with the Hub v3 schema. For proposals, write the index to a separate output path and validate that file before replacing the catalog.

## Review and publication

Keep ordinary CI read-only. The Quirk upstream workflow compares vendored scripts with the source designated in `SOURCE.json`. Review attribution, the license, and compatibility evidence before approving a source change. Production catalog changes and releases require explicit approval.
