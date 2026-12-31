# Verification — template_autoresearch_project

Run these checks from a clean checkout:

```bash
python -m pytest -q
```

| Surface | Verified by |
| --- | --- |
| Tests | `python -m pytest -q` |
| Manuscript sources | files listed in `docs/manuscript/config.yaml` exist, are non-empty, and contain no unresolved placeholders |
| Documentation | `docs/` pages and local links resolve |
| Versioning | version `0.4.0` is consistent across metadata files |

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
