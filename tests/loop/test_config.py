"""Tests for project configuration loading."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml
from infrastructure.autoresearch import build_autoresearch_plan, parse_string_sequence

from template_autoresearch_project.loop.config import (
    _project_plan,
    build_loop_config,
    load_human_review,
    load_loop_config,
    load_manuscript_loop_settings,
)


def test_load_loop_config_reads_questions_and_artifacts(project_root: Path) -> None:
    repo_root = project_root.parents[2]
    plan = build_autoresearch_plan(repo_root, project_root.name)
    config = load_loop_config(project_root, plan)
    assert _project_plan(project_root).repo_root == repo_root

    assert config.topic.startswith("Deterministic bounded AutoResearch")
    assert len(config.research_questions) == 6
    assert "output/data/autoresearch_loop.json" in config.required_artifacts
    assert "output/data/mnist_task_config.json" in config.required_artifacts
    assert "output/data/ml_task_results.json" in config.required_artifacts
    assert "artifact_manifest" in config.quality_checks
    assert "security_profile" in config.quality_checks
    assert config.security_profile.enabled is True
    assert config.security_profile.mode == "local_deterministic"
    assert config.human_review.publication_approved is False
    assert config.human_review.source_exists is True


def test_plan_is_bound_to_the_requested_project(tmp_path: Path) -> None:
    source = Path(__file__).resolve().parents[2]
    project = tmp_path / "standalone-fork"
    for name in (
        "pyproject.toml", "autoresearch.yaml", "domain_profile.yaml", "experiment_plan.yaml",
        "human_review.yaml", "docs/manuscript/config.yaml",
        "docs/manuscript/00_abstract.md",
    ):
        destination = project / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, destination)
    overlay = project / "autoresearch.yaml"
    settings = yaml.safe_load(overlay.read_text(encoding="utf-8"))
    settings["topic"] = "Fork-specific research question"
    settings["budget"]["max_iterations"] = 3
    overlay.write_text(yaml.safe_dump(settings), encoding="utf-8")

    config = load_loop_config(project)
    assert config.topic == settings["topic"]
    assert config.budget_policy.max_iterations == 3
    assert config.security_profile.enabled
    assert config.benchmark_tasks and config.review_gates
    assert set(settings["required_artifacts"]) <= set(config.required_artifacts)

    platform = tmp_path / "platform"
    shadow = platform / "projects" / "active" / project.name
    shadow.mkdir(parents=True)
    (shadow / "autoresearch.yaml").write_text("topic: Wrong project\n", encoding="utf-8")
    for root in (None, platform):
        plan = _project_plan(project, root)
        assert plan.repo_root == (root or project).resolve()
        assert plan.project_root == project.resolve()
        assert Path(plan.config.source_path) == overlay.resolve()
        assert plan.config.strict and plan.config.topic == settings["topic"]
        assert plan.config.budget_policy.max_iterations == 3
        assert plan.quality_checks == tuple(settings["quality_checks"])
        assert plan.stage_gates == tuple(settings["stage_gates"])


def test_build_loop_config_uses_plan_required_artifacts(project_root: Path) -> None:
    repo_root = project_root.parents[2]
    plan = build_autoresearch_plan(repo_root, project_root.name)
    settings = load_manuscript_loop_settings(project_root)
    config = build_loop_config(plan, settings)

    assert config.required_artifacts == plan.required_artifacts
    assert config.quality_checks == plan.quality_checks
    assert config.topic == plan.config.topic
    assert config.security_profile == plan.config.security_profile
    assert config.human_review.publication_approved is False


def test_load_human_review_defaults_when_missing(tmp_path: Path) -> None:
    state = load_human_review(tmp_path / "human_review.yaml")

    assert state.publication_approved is False
    assert state.source_exists is False
    assert state.decisions["proposal_review"] == "deferred"


def test_load_human_review_accepts_human_approval(tmp_path: Path) -> None:
    path = tmp_path / "human_review.yaml"
    path.write_text(
        """
schema: template-autoresearch-human-review-v1
publication_approved: true
reviewer: Human Reviewer
reviewed_at: 2026-05-26
decisions:
  proposal_review: approved
  evidence_review: approved
notes: approved after inspection
""",
        encoding="utf-8",
    )

    state = load_human_review(path)

    assert state.publication_approved is True
    assert state.reviewer == "Human Reviewer"
    assert state.decisions["evidence_review"] == "approved"


def test_load_human_review_rejects_generated_like_self_approval(tmp_path: Path) -> None:
    path = tmp_path / "human_review.yaml"
    path.write_text(
        """
schema: template-autoresearch-human-review-v1
publication_approved: true
reviewer: ""
reviewed_at: null
decisions:
  proposal_review: approved
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="approvals require reviewer"):
        load_human_review(path)


def test_load_human_review_rejects_stale_reviewed_at_when_unapproved(tmp_path: Path) -> None:
    path = tmp_path / "human_review.yaml"
    path.write_text(
        """
schema: template-autoresearch-human-review-v1
publication_approved: false
reviewer: Human Reviewer
reviewed_at: 2026-05-26
decisions:
  proposal_review: deferred
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="reviewed_at must be null"):
        load_human_review(path)


def test_load_loop_config_rejects_missing_questions(tmp_path: Path) -> None:
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir()
    (manuscript / "config.yaml").write_text("project_config: {}\n", encoding="utf-8")

    with pytest.raises(ValueError, match="research_questions"):
        load_manuscript_loop_settings(tmp_path)


def test_load_loop_config_rejects_invalid_project_config(tmp_path: Path) -> None:
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir()
    (manuscript / "config.yaml").write_text("project_config: []\n", encoding="utf-8")

    with pytest.raises(ValueError, match="must be a mapping"):
        load_manuscript_loop_settings(tmp_path)


def test_load_loop_config_rejects_invalid_yaml_root(tmp_path: Path) -> None:
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir()
    (manuscript / "config.yaml").write_text("- invalid\n", encoding="utf-8")

    with pytest.raises(ValueError, match="YAML root"):
        load_manuscript_loop_settings(tmp_path)


def test_load_loop_config_rejects_invalid_question_entries(tmp_path: Path) -> None:
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir()
    (manuscript / "config.yaml").write_text(
        "project_config:\n  research_questions:\n    - not-a-mapping\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="entries must be mappings"):
        load_manuscript_loop_settings(tmp_path)


def test_load_loop_config_rejects_incomplete_question(tmp_path: Path) -> None:
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir()
    (manuscript / "config.yaml").write_text(
        "project_config:\n  research_questions:\n    - id: rq\n      question: Missing evidence\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="expected_evidence"):
        load_manuscript_loop_settings(tmp_path)


def test_parse_string_sequence_accepts_defaults_and_scalars() -> None:
    assert parse_string_sequence(None, default=("x",)) == ("x",)
    assert parse_string_sequence("x", default=()) == ("x",)
    assert parse_string_sequence(["x", "y"], default=()) == ("x", "y")
    with pytest.raises(ValueError, match="list values"):
        parse_string_sequence(["x", 1], default=())
    with pytest.raises(ValueError, match="sequence values"):
        parse_string_sequence({"x": "y"}, default=())
