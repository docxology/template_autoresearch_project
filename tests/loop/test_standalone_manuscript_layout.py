"""Regression coverage for the standalone ``docs/manuscript`` layout."""

from __future__ import annotations

import shutil
from pathlib import Path

from template_autoresearch_project.diagnostics.source_ledger import validate_source_ledger_contract
from template_autoresearch_project.loop.config import load_manuscript_loop_settings
from template_autoresearch_project.loop.settlement import settle_standalone_hydration


def test_standalone_readers_and_hydration_resolve_docs_manuscript(
    tmp_path: Path,
    project_root: Path,
    repo_root: Path,
) -> None:
    project = tmp_path / project_root.name
    shutil.copytree(project_root, project, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))

    assert not (project / "manuscript").exists()
    assert (project / "docs" / "manuscript" / "config.yaml").is_file()

    settings = load_manuscript_loop_settings(project)
    assert settings.research_questions
    assert validate_source_ledger_contract(project) == []

    hydrated = settle_standalone_hydration(project, repo_root)
    assert hydrated
    assert (project / "output" / "manuscript" / "hydration_manifest.json").is_file()
