"""Smoke tests for thin project scripts."""

from __future__ import annotations

import os
import py_compile
import runpy
import subprocess
import sys
from pathlib import Path

from template_autoresearch_project.loop.models import AutoResearchLoopResult

SCRIPT_NAMES = (
    "run_autoresearch_loop.py",
    "z_generate_manuscript_variables.py",
    "check_source_ledger.py",
    "regenerate_mnist_fixture.py",
)


def _script_source(project_root: Path, name: str) -> str:
    return (project_root / "scripts" / name).read_text(encoding="utf-8")


def test_project_scripts_use_shared_bootstrap(project_root: Path) -> None:
    for name in SCRIPT_NAMES:
        source = _script_source(project_root, name)
        assert "from _bootstrap import ensure_project_paths" in source
        assert "sys.path.insert" not in source


def test_bootstrap_uses_only_project_or_platform_roots(tmp_path: Path) -> None:
    from template_autoresearch_project.loop.config import _repository_root

    script = Path(__file__).resolve().parents[1] / "scripts" / "_bootstrap.py"
    ensure_paths = runpy.run_path(str(script))["ensure_project_paths"]
    platform = tmp_path / "platform"
    (platform / "infrastructure").mkdir(parents=True)
    (platform / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    standalone = platform / "unrelated" / "nested" / "standalone"
    standalone.mkdir(parents=True)
    original = sys.path[:]
    try:
        assert ensure_paths(standalone) == _repository_root(standalone) == standalone.resolve()
        assert str(platform) not in sys.path
        for location in ("projects", "projects/templates", "projects/active"):
            project = platform / location / "example"
            project.mkdir(parents=True)
            assert ensure_paths(project) == _repository_root(project) == platform.resolve()
        assert ensure_paths(standalone, repo_root=platform) == platform.resolve()
    finally:
        sys.path[:] = original


def test_run_autoresearch_loop_script_is_thin_orchestrator(project_root: Path) -> None:
    script = project_root / "scripts" / "run_autoresearch_loop.py"
    py_compile.compile(str(script), doraise=True)

    source = _script_source(project_root, script.name)
    assert "from template_autoresearch_project.loop.loop import run_autoresearch_loop" in source
    assert "run_autoresearch_loop(PROJECT_ROOT, REPO_ROOT)" in source


def test_check_source_ledger_script_is_thin_orchestrator(project_root: Path) -> None:
    script = project_root / "scripts" / "check_source_ledger.py"
    py_compile.compile(str(script), doraise=True)

    source = _script_source(project_root, script.name)
    assert "from template_autoresearch_project.diagnostics.source_ledger import" in source
    assert "validate_source_ledger_contract(PROJECT_ROOT)" in source


def test_regenerate_mnist_fixture_script_is_thin_orchestrator(project_root: Path) -> None:
    script = project_root / "scripts" / "regenerate_mnist_fixture.py"
    py_compile.compile(str(script), doraise=True)

    source = _script_source(project_root, script.name)
    assert "from template_autoresearch_project.ml.mnist_fixture import regenerate_mnist_fixture" in source
    assert "regenerate_mnist_fixture(PROJECT_ROOT)" in source


def test_manuscript_variable_script_writes_resolved_sources(
    project_root: Path, autoresearch_loop_result: AutoResearchLoopResult
) -> None:
    assert autoresearch_loop_result.readiness_valid
    script = project_root / "scripts" / "z_generate_manuscript_variables.py"
    env = {
        key: value
        for key, value in os.environ.items()
        if not (key.startswith("COV_CORE_") or key.startswith("COVERAGE_"))
    }
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=project_root,
        text=True,
        capture_output=True,
        env=env,
    )

    assert result.returncode == 0, result.stderr
    assert "manuscript_variables.json" in result.stdout
