# Manuscript

The manuscript uses `{{TOKEN}}` placeholders that are hydrated by
`scripts/z_generate_manuscript_variables.py` into `output/manuscript/` before
rendering.

The `files` list in `config.yaml` orders the abstract, introduction, methodology,
results, conclusion, and references. The offline Markdown check reads these
sources and substitutes the loop's `output/data/manuscript_variables.json`.
After changing the task or its inputs, rerun the [analysis scripts](../../README.md#quick-start)
before rendering. From the project root, use a separate output directory to
keep this check outside the publication inventory.

```bash
render_dir="$(mktemp -d)"
python .github/checks/render_manuscript.py --root . --output-dir "$render_dir" --formats md
python .github/checks/render_manuscript.py --root . --output-dir "$render_dir" --check
```

Inspect `_combined_manuscript.md` in that directory. Missing or blank token
values fail validation. The check compares the source, config, bibliography,
variable map, and rendered file hashes with `render_manifest.json`.

`source_ledger.yaml` is the offline citation-source ledger for the
current-trends survey section. It uses schema
`template-autoresearch-source-ledger-v1`; each row declares `citekey`,
`canonical_url`, `source_tier`, and `checked_as_of`. Project tests validate
shape, HTTPS canonical URLs, non-future ISO dates, allowed source tiers,
BibTeX coverage, and numbered manuscript citation coverage without making
network calls.
