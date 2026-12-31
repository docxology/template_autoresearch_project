"""Source-aware manuscript hydration for the standalone ``docs/manuscript`` layout.

The shared platform hydration helper assumes a top-level ``manuscript/``
directory. This exemplar keeps its sources under ``docs/manuscript/``; these
wrappers preserve the platform's bounded, ownership-aware checks while
selecting the same source directory as the rest of the project.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from pathlib import Path

from infrastructure.core.files.portability import PUBLICATION_TEXT_SUFFIXES, sanitize_machine_local_text
from infrastructure.core.files.secure_write import (
    atomic_write_bytes_confined,
    read_bytes_confined,
    unlink_confined,
)
from infrastructure.core.project_paths import resolve_source_manuscript_dir
from infrastructure.rendering.manuscript_injection import (
    _HYDRATION_FILE_BYTES,
    _HYDRATION_MANIFEST,
    _HYDRATION_MANIFEST_BYTES,
    _HYDRATION_SCHEMA,
    _HYDRATION_TOTAL_BYTES,
    EXCLUDED_DOC_FILENAMES,
    _hydration_member,
    _stale_hydration_members,
    _verify_hydration_sources,
    validate_project_selection,
)


def _check_source_candidate(candidate: Path) -> None:
    """Validate a manuscript candidate before its contents are inspected."""
    if candidate.is_symlink():
        raise ValueError("hydration refuses a linked source manuscript directory")
    if candidate.exists() and not candidate.is_dir():
        raise ValueError("hydration requires a regular source manuscript directory")
    if not candidate.is_dir():
        return
    entries = list(candidate.iterdir())
    if len(entries) > 512 or any(path.is_symlink() for path in entries):
        raise ValueError("hydration refuses linked or unbounded manuscript source entries")


def _source_manuscript_dir(root: Path) -> Path:
    """Return the regular populated source manuscript directory for *root*."""
    source = resolve_source_manuscript_dir(root, check_candidate=_check_source_candidate)
    if not source.is_dir() or source.is_symlink():
        raise ValueError("hydration requires a regular source manuscript directory")
    return source


def validate_hydration_paths(project_root: Path, *, retain_variables: bool = False) -> None:
    """Refuse linked input/output directories before project variable computation."""
    root = validate_project_selection(project_root, project_root.name)
    _source_manuscript_dir(root)
    for directory in (root / "output", root / "output" / "manuscript"):
        if directory.is_symlink() or directory.exists() and not directory.is_dir():
            raise ValueError("hydration refuses linked or non-directory output paths")
    if retain_variables:
        variables_path = root / "output/data/manuscript_variables.json"
        parent = variables_path.parent
        if parent.is_symlink() or variables_path.is_symlink():
            raise ValueError("manuscript variables refuse linked output paths")
        if parent.exists() and not parent.is_dir():
            raise ValueError("manuscript variables require a data directory")
        if variables_path.exists() and not variables_path.is_file():
            raise ValueError("manuscript variables require a regular file")


def _hydration_source_bytes(root: Path, source: Path) -> dict[str, bytes]:
    """Read the same bounded, Source-admitted members for planning and writing."""
    entries = sorted(source.iterdir())
    if len(entries) > 512:
        raise ValueError("hydration source exceeds its file-count budget")
    originals: dict[str, bytes] = {}
    total = 0
    for path in entries:
        if path.is_symlink():
            raise ValueError("hydration refuses linked manuscript source entries")
        if not path.is_file() or path.name in EXCLUDED_DOC_FILENAMES or not _hydration_member(path.name):
            continue
        content = read_bytes_confined(root, path, max_bytes=_HYDRATION_FILE_BYTES)
        total += len(content)
        if total > _HYDRATION_TOTAL_BYTES:
            raise ValueError("hydration exceeds its aggregate byte budget")
        originals[path.name] = content
    return originals


def stale_hydration_paths(project_root: Path) -> tuple[Path, ...]:
    """Return sorted, existing prior-owned members absent from admitted Source."""
    validate_hydration_paths(project_root)
    root = project_root.absolute()
    source = _source_manuscript_dir(root)
    originals = _hydration_source_bytes(root, source)
    stale = _stale_hydration_members(root, source, root / "output" / "manuscript", originals)
    _verify_hydration_sources(root, source, originals)
    return tuple(path for path, _digest in stale)


def hydrate_manuscript_tree(
    project_root: Path,
    render: Callable[[str, str], str],
    *,
    dry_run: bool = False,
) -> tuple[int, int]:
    """Prepare every source before confined writes; retain unrelated destination files."""
    validate_hydration_paths(project_root)
    root = project_root.absolute()
    source = _source_manuscript_dir(root)
    destination = root / "output" / "manuscript"
    originals = _hydration_source_bytes(root, source)
    prepared: dict[str, bytes] = {}
    changed = injected = total = 0
    for name, content in originals.items():
        path = source / name
        if path.suffix == ".md":
            text = content.decode("utf-8")
            result = render(path.name, text)
            if not isinstance(result, str):
                raise ValueError("manuscript renderer must return text")
            result = sanitize_machine_local_text(result)
            changed += result != text
            injected += len(re.findall(r"\{\{(\w+)\}\}", text)) - len(re.findall(r"\{\{(\w+)\}\}", result))
            content = result.encode("utf-8")
        elif path.suffix.lower() in PUBLICATION_TEXT_SUFFIXES:
            try:
                text = content.decode("utf-8")
            except UnicodeDecodeError:
                pass
            else:
                if path.name == "config.yaml":
                    from infrastructure.validation.content.manuscript_config import unresolved_config_text_tokens

                    tokens = unresolved_config_text_tokens(text)
                    if tokens:
                        raise ValueError("unresolved config token(s) before normalization: " + ", ".join(tokens))
                result = sanitize_machine_local_text(text)
                if result != text:
                    content = result.encode("utf-8")
                    changed += 1
        if len(content) > _HYDRATION_FILE_BYTES:
            raise ValueError("hydrated member exceeds its file-size budget")
        total += len(content) + len(originals[path.name])
        if total > _HYDRATION_TOTAL_BYTES:
            raise ValueError("hydration exceeds its aggregate byte budget")
        prepared[path.name] = content
    stale = _stale_hydration_members(root, source, destination, prepared)
    manifest_path = destination / _HYDRATION_MANIFEST
    # Re-read through no-follow descriptors before any mutation, including dry runs.
    _verify_hydration_sources(root, source, originals)
    manifest = {
        "schema_version": _HYDRATION_SCHEMA,
        "files": {name: hashlib.sha256(content).hexdigest() for name, content in sorted(prepared.items())},
    }
    manifest_bytes = (json.dumps(manifest, sort_keys=True) + "\n").encode()
    if len(manifest_bytes) > _HYDRATION_MANIFEST_BYTES:
        raise ValueError("hydration ownership manifest exceeds its byte budget")
    if dry_run:
        return changed, injected
    for name, content in prepared.items():
        atomic_write_bytes_confined(root, destination / name, content)
    for path, digest in stale:
        content = read_bytes_confined(root, path, max_bytes=_HYDRATION_FILE_BYTES)
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError("stale generated manuscript changed before removal")
        unlink_confined(root, path)
    atomic_write_bytes_confined(root, manifest_path, manifest_bytes)
    return changed, injected
