"""Regression coverage for the standalone ``docs/manuscript`` layout."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from template_autoresearch_project.diagnostics.source_ledger import validate_source_ledger_contract
from template_autoresearch_project.loop.config import load_manuscript_loop_settings
from template_autoresearch_project.loop.manuscript_hydration import (
    hydrate_manuscript_tree,
    stale_hydration_paths,
    validate_hydration_paths,
)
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


def _minimal_docs_project(tmp_path: Path, name: str = "project") -> Path:
    project = tmp_path / name
    source = project / "docs" / "manuscript"
    source.mkdir(parents=True)
    (source / "00_abstract.md").write_text("# Abstract\n\n{{TOKEN}}\n", encoding="utf-8")
    (source / "config.yaml").write_text("paper:\n  title: Probe\n", encoding="utf-8")
    return project


def test_docs_manuscript_hydration_refuses_linked_or_missing_sources(tmp_path: Path) -> None:
    project = _minimal_docs_project(tmp_path)
    validate_hydration_paths(project, retain_variables=True)

    output = project / "output"
    output.mkdir()
    blocked = output / "manuscript"
    blocked.write_text("not a directory", encoding="utf-8")
    with pytest.raises(ValueError, match="non-directory output"):
        validate_hydration_paths(project)
    blocked.unlink()
    variables = project / "output" / "data" / "manuscript_variables.json"
    variables.mkdir(parents=True)
    with pytest.raises(ValueError, match="regular file"):
        validate_hydration_paths(project, retain_variables=True)
    shutil.rmtree(project / "output")

    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(ValueError, match="regular source manuscript"):
        validate_hydration_paths(empty)

    linked = tmp_path / "linked"
    (linked / "docs").mkdir(parents=True)
    (linked / "docs" / "manuscript").symlink_to(project / "docs" / "manuscript", target_is_directory=True)
    with pytest.raises(ValueError, match="linked source manuscript"):
        validate_hydration_paths(linked)

    not_directory = _minimal_docs_project(tmp_path, "file-source")
    shutil.rmtree(not_directory / "docs" / "manuscript")
    (not_directory / "docs" / "manuscript").write_text("not a directory", encoding="utf-8")
    with pytest.raises(ValueError, match="regular source manuscript"):
        validate_hydration_paths(not_directory)

    linked_entry = _minimal_docs_project(tmp_path, "linked-entry")
    target = tmp_path / "outside.md"
    target.write_text("# Outside\n", encoding="utf-8")
    (linked_entry / "docs" / "manuscript" / "01_extra.md").symlink_to(target)
    with pytest.raises(ValueError, match="linked or unbounded"):
        validate_hydration_paths(linked_entry)


def test_docs_manuscript_hydration_enforces_render_and_config_contracts(tmp_path: Path) -> None:
    project = _minimal_docs_project(tmp_path, "render")
    changed, injected = hydrate_manuscript_tree(
        project,
        lambda _name, text: text.replace("{{TOKEN}}", "resolved"),
        dry_run=True,
    )
    assert (changed, injected) == (1, 1)
    assert not (project / "output").exists()

    with pytest.raises(ValueError, match="renderer must return text"):
        hydrate_manuscript_tree(project, lambda _name, _text: 1)  # type: ignore[arg-type,return-value]

    (project / "docs" / "manuscript" / "config.yaml").write_text("title: {{TOKEN}}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unresolved config token"):
        hydrate_manuscript_tree(project, lambda _name, text: text.replace("{{TOKEN}}", "resolved"))


def test_docs_manuscript_hydration_removes_owned_stale_members(tmp_path: Path) -> None:
    project = _minimal_docs_project(tmp_path, "stale")
    source = project / "docs" / "manuscript" / "01_extra.md"
    source.write_text("# Extra\n", encoding="utf-8")
    render = lambda _name, text: text.replace("{{TOKEN}}", "resolved")  # noqa: E731
    hydrate_manuscript_tree(project, render)
    rendered = project / "output" / "manuscript" / "01_extra.md"
    assert rendered.is_file()
    assert "{{TOKEN}}" not in (project / "output" / "manuscript" / "00_abstract.md").read_text(encoding="utf-8")

    rendered.write_text("# Edited stale\n", encoding="utf-8")
    source.unlink()
    with pytest.raises(ValueError, match="stale generated manuscript was edited"):
        hydrate_manuscript_tree(project, render)

    rendered.write_text("# Extra\n", encoding="utf-8")
    assert stale_hydration_paths(project) == (rendered.resolve(),)
    hydrate_manuscript_tree(project, render)
    assert not rendered.exists()
    assert (project / "output" / "manuscript" / "hydration_manifest.json").is_file()
