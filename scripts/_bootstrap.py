"""Shared sys.path bootstrap for thin project scripts."""

from __future__ import annotations

import sys
from pathlib import Path


def ensure_project_paths(project_root: Path, *, repo_root: Path | None = None) -> Path:
    """Insert project, src, and repo roots on ``sys.path`` and return repo root."""
    project_root = project_root.resolve()
    if repo_root is None:
        # Only a real projects/ tree supplies a platform import root. A standalone
        # checkout uses its installed SDK and must not import from arbitrary parents.
        repo_root = next(
            (
                parent.parent
                for parent in (project_root.parent, project_root.parent.parent)
                if parent.name == "projects"
                and (parent.parent / "infrastructure").is_dir()
                and (parent.parent / "pyproject.toml").is_file()
            ),
            project_root,
        )
    repo_root = repo_root.resolve()
    for path in (project_root, project_root / "src", repo_root):
        path_text = str(path)
        if path_text not in sys.path:
            sys.path.insert(0, path_text)
    return repo_root
