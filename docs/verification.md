# Verification — template_autoresearch_project

Prepare the [standalone test environment](../STANDALONE.md#full-suite-source-integration)
and run these checks from a clean checkout:

```bash
python -m pytest -q
```

| Surface | Verified by |
| --- | --- |
| Tests | `python -m pytest -q` |
| Manuscript sources | [render and check](manuscript/README.md) all six declared sections with the loop's variable map |
| Documentation | `docs/` pages and local links resolve |
| Vendored container assets | [docker README](../_template_resources/infrastructure/docker/README.md) documents the platform-root inputs required to materialize a Compose build context |
| Versioning | package, citation, CodeMeta, Zenodo metadata, and paper declare `0.4.0`. The last published deposit retains its own version |

Run `actionlint .github/workflows/ci.yml` to check workflow expressions.
The project test suite, source ledger and manifest checks use the offline
provider prepared in the runner temporary directory. Each step declares
`PYTHONPATH` locally so checkout and dependency installation run without
the project import path. Run `python -m pytest tests/test_repository_layout.py -q`
to check this boundary.

## Expected results

Tests pass and the repository satisfies the required checks of
`docs/repository-standard.md`. Record exact command output when changing
results, figures, or manuscript claims.
