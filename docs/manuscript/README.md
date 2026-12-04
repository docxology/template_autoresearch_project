# Manuscript

The manuscript uses `{{TOKEN}}` placeholders that are hydrated by
`scripts/z_generate_manuscript_variables.py` into `output/manuscript/` before
rendering.

`source_ledger.yaml` is the offline citation-source ledger for the
current-trends survey section. It uses schema
`template-autoresearch-source-ledger-v1`; each row declares `citekey`,
`canonical_url`, `source_tier`, and `checked_as_of`. Project tests validate
shape, HTTPS canonical URLs, non-future ISO dates, allowed source tiers,
BibTeX coverage, and numbered manuscript citation coverage without making
network calls.

## Read the manuscript

- [Abstract](00_abstract.md) and [introduction](01_introduction.md)
- [Methodology](02_methodology.md), [results](03_results.md), and [conclusion](04_conclusion.md)
- [References](99_references.md), [bibliography](references.bib), and [source ledger](source_ledger.yaml)
- [Configuration](config.yaml) and [runbook](../runbook.md)

## Reader editions

Use the [pinned runbook](../runbook.md) to build the current source as a PDF
article, HTML pages, and slide decks. Stage 04 records the new reader's
validation and source provenance.

The tracked [PDF](../../output/pdf/template_autoresearch_project_combined.pdf)
and [HTML files](../../output/web/) come from an earlier build. They predate
the benchmark table and page layout fixes now in the source. The separate
[v0.3.2 release](https://github.com/docxology/template_autoresearch_project/releases/tag/v0.3.2)
contains the archived publication PDF.
