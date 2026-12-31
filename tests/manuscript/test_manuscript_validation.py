"""Exercise the offline publication check against real sources and loop variables."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from infrastructure.rendering.manuscript_injection import substitute_manuscript_text

from template_autoresearch_project.loop.models import AutoResearchLoopResult

SCRIPT = Path(__file__).resolve().parents[2] / ".github/checks/render_manuscript.py"
SECTIONS = [
    "00_abstract.md",
    "01_introduction.md",
    "02_methodology.md",
    "03_results.md",
    "04_conclusion.md",
    "99_references.md",
]
VARIABLES = Path("output/data/manuscript_variables.json")


@pytest.fixture
def paper(tmp_path: Path, project_root: Path, autoresearch_loop_result: AutoResearchLoopResult) -> Path:
    assert autoresearch_loop_result.readiness_valid
    manuscript = Path("docs/manuscript")
    for name in [*SECTIONS, "config.yaml", "config.yaml.example", "references.bib", "README.md"]:
        destination = tmp_path / manuscript / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(project_root / manuscript / name, destination)
    (tmp_path / VARIABLES).parent.mkdir(parents=True)
    shutil.copyfile(project_root / VARIABLES, tmp_path / VARIABLES)
    return tmp_path


def _render(root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    # CI's publication check must work without PyYAML or a platform installation.
    return subprocess.run(
        [
            sys.executable, "-I", "-S", "-B", str(SCRIPT), "--root", str(root),
            "--output-dir", str(root / "render"), "--formats", "md", *extra,
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


def test_renderer_publishes_the_ordered_hydrated_paper(paper: Path) -> None:
    source = paper / "docs/manuscript"
    for config in ("config.yaml", "config.yaml.example"):
        assert yaml.safe_load((source / config).read_text(encoding="utf-8"))["files"] == SECTIONS
    run = _render(paper)
    assert run.returncode == 0, run.stderr
    check = _render(paper, "--check")
    assert check.returncode == 0, check.stdout
    variables = json.loads((paper / VARIABLES).read_text(encoding="utf-8"))
    expected = []
    for name in SECTIONS:
        section, unresolved = substitute_manuscript_text((source / name).read_text(encoding="utf-8"), variables)
        assert not unresolved
        expected.append(section.strip())
    combined = (paper / "render/_combined_manuscript.md").read_text(encoding="utf-8")
    assert combined == "\n\n".join(expected) + "\n"
    assert re.findall(r"^# (\w+)", combined, re.MULTILINE) == [
        "Abstract", "Introduction", "Methodology", "Results", "Conclusion", "References",
    ]
    assert "{{" not in combined
    manifest = json.loads((paper / "render/render_manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["sources"]) == set(SECTIONS)
    assert manifest["variables"] == hashlib.sha256((paper / VARIABLES).read_bytes()).hexdigest()


@pytest.mark.parametrize("value", ["missing", "unknown", "blank", "nested", "wrong-type", "invalid-json"])
def test_renderer_rejects_unresolved_or_invalid_variables(paper: Path, value: str) -> None:
    path = paper / VARIABLES
    values = json.loads(path.read_text(encoding="utf-8"))
    if value == "missing":
        path.unlink()
    elif value == "invalid-json":
        path.write_text("{", encoding="utf-8")
    else:
        if value == "unknown":
            del values["AUTORESEARCH_TOPIC"]
        else:
            values["AUTORESEARCH_TOPIC"] = {"blank": "  ", "nested": "{{OTHER}}", "wrong-type": 42}[value]
        path.write_text(json.dumps(values), encoding="utf-8")
    run = _render(paper)
    assert run.returncode == 2
    failure = "variables" if value in {"wrong-type", "invalid-json"} else "placeholders"
    assert f"manuscript.{failure}" in run.stderr
    assert not (paper / "render/_combined_manuscript.md").exists()


@pytest.mark.parametrize("name", ["config.yaml", "references.bib", "00_abstract.md", VARIABLES.name])
def test_check_rejects_changed_inputs(paper: Path, name: str) -> None:
    run = _render(paper)
    assert run.returncode == 0, run.stderr
    path = paper / (VARIABLES if name == VARIABLES.name else Path("docs/manuscript") / name)
    text = path.read_text(encoding="utf-8")
    if name == "config.yaml":
        text = (
            text.replace(SECTIONS[0], "swap.md").replace(SECTIONS[1], SECTIONS[0]).replace("swap.md", SECTIONS[1])
        )
    else:
        text += "\n"
    path.write_text(text, encoding="utf-8")
    check = _render(paper, "--check")
    assert check.returncode == 1
    assert "[FAIL] manuscript.render.sources" in check.stdout


def test_check_requires_the_combined_paper_in_the_manifest(paper: Path) -> None:
    run = _render(paper)
    assert run.returncode == 0, run.stderr
    path = paper / "render/render_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    del manifest["outputs"]["_combined_manuscript.md"]
    path.write_text(json.dumps(manifest), encoding="utf-8")
    check = _render(paper, "--check")
    assert check.returncode == 1
    assert "[FAIL] manuscript.render.outputs" in check.stdout
