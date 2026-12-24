"""Repository-layout guards for the canonical package tree."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
_LEGACY_IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+src\.", re.MULTILINE)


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


