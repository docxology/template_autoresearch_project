"""Repository-layout guards for the canonical package tree."""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
_LEGACY_IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+src\.", re.MULTILINE)


def test_catalog_versions_match_the_package() -> None:
    import yaml
    from template_autoresearch_project import __version__

    metadata = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = metadata["project"]["version"]
    assert __version__ == version
    paper = yaml.safe_load((PROJECT_ROOT / "docs/manuscript/config.yaml").read_text(encoding="utf-8"))
    assert paper["paper"]["version"] == paper["publication"]["intended_version"] == version
    assert yaml.safe_load((PROJECT_ROOT / "CITATION.cff").read_text(encoding="utf-8"))["version"] == version
    for name in ("codemeta.json", ".zenodo.json"):
        assert json.loads((PROJECT_ROOT / name).read_text(encoding="utf-8"))["version"] == version, name


def test_src_top_level_contains_only_the_package() -> None:
    src = PROJECT_ROOT / "src"
    entries = sorted(
        path.name
        for path in src.iterdir()
        if not path.name.startswith(".") and path.name != "__pycache__"
    )
    assert entries == ["AGENTS.md", "README.md", "__init__.py", "template_autoresearch_project"]


def test_tests_do_not_import_the_removed_legacy_src_tree() -> None:
    offenders = []
    for path in sorted((PROJECT_ROOT / "tests").rglob("test_*.py")):
        text = path.read_text(encoding="utf-8")
        if _LEGACY_IMPORT_RE.search(text):
            offenders.append(path.relative_to(PROJECT_ROOT).as_posix())
    assert offenders == []


def test_vendored_compose_build_inputs_are_present_or_documented() -> None:
    import yaml

    docker_dir = PROJECT_ROOT / "_template_resources/infrastructure/docker"
    compose = yaml.safe_load((docker_dir / "docker-compose.yml").read_text(encoding="utf-8"))
    build = compose["services"]["research-template"]["build"]
    context = (docker_dir / build["context"]).resolve()
    dockerfile = (context / build["dockerfile"]).resolve()
    assert context == (PROJECT_ROOT / "_template_resources").resolve()
    assert dockerfile == (docker_dir / "Dockerfile").resolve()
    assert dockerfile.is_file()

    dockerfile_text = dockerfile.read_text(encoding="utf-8")
    copy_line = re.search(
        r"^COPY\s+[^\n]*\bpyproject\.toml\s+uv\.lock\s+\.python-version\b",
        dockerfile_text,
        re.MULTILINE,
    )
    assert copy_line, "Dockerfile dependency COPY inputs changed; update this check"
    inputs = ("pyproject.toml", "uv.lock", ".python-version")
    missing = [name for name in inputs if not (context / name).is_file()]
    readme = (docker_dir / "README.md").read_text(encoding="utf-8")
    if missing:
        # Reference-only snapshot: the materialization prerequisite must be explicit.
        assert "reference" in readme.lower()
        assert "materializ" in readme.lower()
        for name in (*missing, "README.md", "LICENSE"):
            assert f"`{name}`" in readme, name
        assert "docker compose" in readme
    else:
        assert not missing

    metadata = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    platform_version = metadata["tool"]["template"]["platform_version"]
    assert f"`research-project-template` {platform_version}" in readme
    assert platform_version in readme


def test_committed_research_object_manifest_matches_checkout() -> None:
    manifest_path = PROJECT_ROOT / "output" / "data" / "research_object_manifest.json"
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert payload["schema"] == "template-autoresearch-research-object-manifest-v2"
    checksum_rows = [
        row for row in payload["artifacts"] if row.get("record_kind") == "upstream_checksum"
    ]
    assert checksum_rows
    for row in checksum_rows:
        path = PROJECT_ROOT / row["path"]
        assert path.is_file(), row["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"], row["path"]

    ledger = payload["source_ledger"]
    assert ledger["record_kind"] == "upstream_checksum"
    assert hashlib.sha256((PROJECT_ROOT / ledger["path"]).read_bytes()).hexdigest() == ledger["sha256"]


def test_autoresearch_config_paths_exist() -> None:
    import yaml

    config = yaml.safe_load((PROJECT_ROOT / "autoresearch.yaml").read_text(encoding="utf-8"))
    for key in ("edit_allowlist", "source_manifests", "required_artifacts"):
        for relative in config.get(key, []):
            assert (PROJECT_ROOT / relative).exists(), (key, relative)


def test_ci_workflow_runs_tests_and_manifest_check() -> None:
    workflow = (PROJECT_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "push:" in workflow
    assert "pull_request:" in workflow
    assert "--cov-fail-under=90" in workflow
    assert "test_repository_layout.py" in workflow


def test_ci_only_provider_consumers_receive_pythonpath() -> None:
    import yaml

    workflow = PROJECT_ROOT / ".github" / "workflows" / "ci.yml"
    job = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]["project-tests"]
    assert "PYTHONPATH" not in (job.get("env") or {})
    expected_path = (
        "${{ runner.temp }}/ci-platform:${{ github.workspace }}/src:${{ github.workspace }}"
    )
    consumers = set()
    for step in job["steps"]:
        command = step.get("run", "")
        assert "PYTHONPATH=" not in command, step.get("name")
        env = step.get("env") or {}
        # Installing pytest with pip does not execute the test suite.
        if "python -m pytest" in command or "python scripts/check_source_ledger.py" in command:
            assert env.get("PYTHONPATH") == expected_path, step.get("name")
            consumers.add(step["name"])
        else:
            assert "PYTHONPATH" not in env, step.get("name")
    assert consumers == {
        "Run project tests with coverage",
        "Validate source ledger",
        "Verify tracked research-object manifest",
    }


_MANUSCRIPT_PATH_RE = re.compile(
    r"(?<!docs/)(?<!output/)(?<!projects/templates/template_autoresearch_project/)(?<!\{project\}/)"
    r"manuscript/(?:config\.yaml(?:\.example)?|source_ledger\.yaml)"
)

_STANDALONE_DOC_PATHS = (
    "README.md",
    "AGENTS.md",
    "STANDALONE.md",
    "TODO.md",
    "docs/TODO.md",
    "docs/configuration.md",
    "docs/outputs.md",
    "docs/standalone.md",
    "docs/AGENTS.md",
    "scripts/README.md",
    "src/AGENTS.md",
    "src/template_autoresearch_project/AGENTS.md",
)


def test_standalone_docs_do_not_reference_removed_top_level_manuscript() -> None:
    offenders = []
    for relative in _STANDALONE_DOC_PATHS:
        text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
        for match in _MANUSCRIPT_PATH_RE.finditer(text):
            offenders.append(f"{relative}: {match.group(0)}")
    assert offenders == []


def test_generated_outputs_do_not_reference_removed_top_level_manuscript() -> None:
    overview = json.loads(
        (PROJECT_ROOT / "output" / "data" / "autoresearch_evidence_overview.json").read_text(encoding="utf-8")
    )
    assert overview["source_ledger"]["path"] == "docs/manuscript/source_ledger.yaml"
    offenders = []
    for path in sorted((PROJECT_ROOT / "output").rglob("*.json")):
        text = path.read_text(encoding="utf-8")
        for match in _MANUSCRIPT_PATH_RE.finditer(text):
            offenders.append(f"{path.relative_to(PROJECT_ROOT).as_posix()}: {match.group(0)}")
    assert offenders == []


def test_claim_ledger_values_match_referenced_artifacts() -> None:
    import yaml

    ledger = yaml.safe_load((PROJECT_ROOT / "data" / "claim_ledger.yaml").read_text(encoding="utf-8"))
    claims = {row["claim_id"]: row for row in ledger["claims"]}
    for claim_id, row in claims.items():
        assert (PROJECT_ROOT / row["artifact_path"]).is_file(), f"{claim_id}: missing artifact_path"
        source_path = str(row["source"]).split()[0]
        assert (PROJECT_ROOT / source_path).is_file(), f"{claim_id}: missing source path"

    mnist = yaml.safe_load((PROJECT_ROOT / "mnist_task.yaml").read_text(encoding="utf-8"))
    results = json.loads((PROJECT_ROOT / "output" / "data" / "ml_task_results.json").read_text(encoding="utf-8"))
    seed_ideas = yaml.safe_load((PROJECT_ROOT / "seed_ideas.yaml").read_text(encoding="utf-8"))
    expected = {
        "ml-candidate-budget": mnist["task"]["max_candidates"],
        "baseline-accuracy": results["baseline_accuracy"],
        "best-reported-accuracy": results["best_accuracy"],
        "accepted-candidate-epochs": results["accepted_candidate"]["epochs"],
        "accepted-seed-ideas": sum(1 for idea in seed_ideas["ideas"] if idea.get("status") == "accepted"),
    }
    assert set(claims) == set(expected)
    for claim_id, value in expected.items():
        assert claims[claim_id]["value"] == value, claim_id


def test_committed_figure_quality_report_is_valid() -> None:
    report = json.loads(
        (PROJECT_ROOT / "output" / "data" / "figure_quality_report.json").read_text(encoding="utf-8")
    )
    assert report["valid"] is True
    assert report["unregistered_pngs"] == []


