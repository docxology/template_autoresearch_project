# Runbook

From this standalone checkout, run the deterministic AutoResearch loop and
manuscript hydration directly (the environment must provide the declared
`research-project-template` dependency; see [`../STANDALONE.md`](../STANDALONE.md)):

```bash
python scripts/run_autoresearch_loop.py
python scripts/z_generate_manuscript_variables.py
python scripts/check_source_ledger.py
```

From a full [`docxology/template`](https://github.com/docxology/template) checkout,
the same project runs through the main template orchestrator:

```bash
./run.sh --pipeline --project template_autoresearch_project --mode core --skip-infra
```

The command executes the standard project stages:

1. Project tests validate config parsing, deterministic ML-task behavior, loop
   generation, manuscript variable hydration, and thin scripts.
2. Project analysis runs `scripts/run_autoresearch_loop.py` and
   `scripts/z_generate_manuscript_variables.py`.
3. Rendering consumes generated manuscript variables and resolved manuscript
   files.
4. Output validation includes AutoResearch readiness because
   `autoresearch.yaml` is present.
5. Copy outputs moves final deliverables into the repository-level `output/`
   tree.

## Loop sequence (`template_autoresearch_project.loop.loop.run_autoresearch_loop`)

1. Compose plan via `build_autoresearch_plan()` and merge manuscript settings
   via `build_loop_config()`.
2. Write core artifacts (plan JSON, loop markdown, stage matrix CSV, figure).
3. Write the first evidence registry snapshot from on-disk artifacts.
4. Run the bounded local MNIST neural-network task and write resolved config,
   results, candidate ledger, confusion matrix, training history, error
   examples, probability records, classification diagnostics, calibration
   report, calibration-bin intervals, candidate accuracy intervals,
   class-balance counts, robustness report, probability diagnostics, bootstrap
   intervals, paired baseline comparison, statistical summary, training
   diagnostics, candidate rank-stability diagnostics, report, benchmark score,
   candidate-selection audit, diagnostic-boundary report, candidate-score
   figure, rank-stability figure, and figure-quality report.
5. Build file-backed claims, write provisional loop payloads, and write
   method-contract artifacts: research program, idea ledger, run ledger,
   deferred review decisions, benchmark grading report, and benchmark scores.
6. Run pre-extrinsic phases: refresh loop payloads provisionally
   (`readiness_valid=False`), write the first local security artifacts and the
   manuscript variable/provenance/figure-block sidecars, and close membership
   with the schema manifest, local research-object manifest, phase ledger, and
   artifact manifest.
7. Run intrinsic readiness checks (domain profile, experiment plan, pipeline
   contracts, thin orchestrators, and AI disclosure via the manuscript variable
   sidecar available in both `docs/manuscript` and `manuscript` layouts).
8. Run extrinsic readiness checks (evidence registry, artifact manifest,
   required artifacts, method ledgers, review gates, benchmark outputs, and
   enabled security artifacts) and write the combined intrinsic + extrinsic
   readiness report.
9. Rebuild claims after readiness reports exist and refresh loop payloads with
   final `readiness_valid` and output paths.
10. Regenerate final figures and figure registry captions from the final loop
    state, including candidate scores, confusion matrix, per-class accuracy,
    learning curves, complexity/accuracy, error examples, calibration,
    classification metrics, confusion pairs, generalization gaps, robustness
    matrix, probability and margin distributions, bootstrap intervals, paired
    correctness, selective accuracy, probability quality, training dynamics,
    candidate rank stability, candidate lifecycle, local class balance, local
    data contact sheet, readiness matrix, closure flow, security-control matrix,
    and integrity chain.
11. Write manuscript variables, registry-backed figure blocks, and variable
    provenance sidecars.
12. Rewrite the compact evidence-registry report, security artifacts, phase
    ledger, schema manifest, local research-object manifest, figure-quality
    report, and artifact manifest.

The evidence registry is validated in memory. By default,
`output/reports/evidence_registry.json` is a compact reviewer-facing summary
with counts and a bounded fact sample. To debug individual registry facts
locally, run the loop with `TEMPLATE_EVIDENCE_REGISTRY_FULL=1`; this additionally
writes `output/reports/evidence_registry_full.json`, which is not part of the
required artifact contract.

Targeted checks (standalone checkout):

```bash
python scripts/run_autoresearch_loop.py
python scripts/z_generate_manuscript_variables.py
python scripts/check_source_ledger.py
python -m pytest tests/ --ignore=tests/loop/test_standalone_hydration.py \
  --cov=src --cov-fail-under=90
```

The installed-wheel acceptance module `tests/loop/test_standalone_hydration.py`
needs a prepared platform checkout and locked build tools; see
[`../STANDALONE.md`](../STANDALONE.md#full-suite-source-integration).

From the full `docxology/template` monorepo checkout:

```bash
uv run python scripts/pipeline/stage_01_test.py --project template_autoresearch_project --project-only --quiet
uv run python scripts/pipeline/stage_02_analysis.py --project template_autoresearch_project
uv run python -m infrastructure.autoresearch.cli plan --project template_autoresearch_project
uv run python -m infrastructure.autoresearch.cli benchmark --project template_autoresearch_project
uv run python -m infrastructure.autoresearch.cli validate --project template_autoresearch_project --fail-on-issues
```

Review `output/reports/autoresearch_review_packet.md` before treating the
generated outputs as publication-ready. The exemplar records review readiness;
it does not approve itself.
Also review `output/reports/autoresearch_security_review.md`; it is local
artifact-integrity evidence, not an external security certification.
Use `output/data/autoresearch_schema_manifest.json` to confirm schema-versioned
JSON governance payloads and `output/data/research_object_manifest.json` to
review the local package of observed paths and checksums.

## Fixture maintenance

The default pipeline uses the checked-in `data/mnist_small.npz` fixture and does
not download MNIST. To intentionally rebuild that fixture, run the manual
maintenance utility:

```bash
python scripts/regenerate_mnist_fixture.py
```

Do not wire this script into project tests, analysis, rendering, validation, or
CI. The maintenance path verifies the fixed HTTPS source URL, file sizes, and
SHA-256 hashes before rewriting the fixture and provenance files.

## Continuous integration

`.github/workflows/ci.yml` runs on pushes to `main` and on every pull request.
The workflow installs the project runtime and dev dependencies, assembles an
offline platform source provider from the vendored
`_template_resources/infrastructure` snapshot (matching the `5.3.0` platform
version declared in `pyproject.toml`), and then runs:

```bash
python -m pytest tests/ \
  --ignore=tests/loop/test_standalone_hydration.py \
  --cov=src --cov-fail-under=90
python scripts/check_source_ledger.py
python -m pytest tests/test_repository_layout.py -q
```

`tests/test_repository_layout.py` verifies that the committed
`output/data/research_object_manifest.json` checksum rows match the checkout,
and that no duplicate legacy modules or `src.*` test imports remain. The
installed-wheel acceptance test stays opt-in because it needs a full platform
checkout with locked build tools.

The vendored `_template_resources/infrastructure/docker/` assets are a
reference snapshot of the platform 5.3.0 container definition. Their Compose
build context is `_template_resources/`, which carries only `infrastructure/`
and omits the platform root files (`pyproject.toml`, `uv.lock`,
`.python-version`, `README.md`, and `LICENSE`) required by the Dockerfile.
Before invoking Compose, materialize a complete platform context as described
in
[`_template_resources/infrastructure/docker/README.md`](../_template_resources/infrastructure/docker/README.md#materializing-a-standalone-build);
`test_repository_layout.py` checks that these inputs stay documented.
