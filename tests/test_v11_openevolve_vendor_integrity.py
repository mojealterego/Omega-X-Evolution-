"""Offline integrity checks for the pinned upstream OpenEvolve source mirror."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
VENDOR_ROOT = ROOT / "third_party" / "openevolve"
UPSTREAM_ROOT = VENDOR_ROOT / "upstream"
MANIFEST_PATH = VENDOR_ROOT / "UPSTREAM.json"


def git_blob_sha1(content: bytes) -> str:
    """Return Git's canonical SHA-1 for a blob, including its type/size header."""
    header = f"blob {len(content)}\0".encode("ascii")
    return hashlib.sha1(header + content, usedforsecurity=False).hexdigest()


@pytest.mark.v11_sil
def test_pinned_openevolve_vendor_matches_every_manifest_blob() -> None:
    manifest: dict[str, Any] = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    assert manifest["schema"] == "omega-v11-upstream-source-pin-v1"
    assert manifest["project"] == "OpenEvolve"
    assert len(manifest["upstream_commit"]) == 40
    entries = manifest["files"]
    assert manifest["source_file_count"] == len(entries)
    assert len({entry["path"] for entry in entries}) == len(entries)

    upstream_root = UPSTREAM_ROOT.resolve()
    total_bytes = 0
    expected_paths: set[str] = set()

    for entry in entries:
        relative = PurePosixPath(entry["path"])
        assert not relative.is_absolute()
        assert ".." not in relative.parts
        path = UPSTREAM_ROOT.joinpath(*relative.parts)
        assert not path.is_symlink(), entry["path"]
        resolved = path.resolve(strict=True)
        assert resolved.is_relative_to(upstream_root)
        assert resolved.is_file()

        content = resolved.read_bytes()
        total_bytes += len(content)
        expected_paths.add(relative.as_posix())

        assert len(content) == entry["size_bytes"], entry["path"]
        assert git_blob_sha1(content) == entry["git_blob_sha1"], entry["path"]

    actual_paths = {
        path.relative_to(UPSTREAM_ROOT).as_posix()
        for path in UPSTREAM_ROOT.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
        and path.suffix not in {".pyc", ".pyo"}
    }
    assert actual_paths == expected_paths
    assert total_bytes == manifest["source_bytes"]

    license_relative = PurePosixPath(manifest["license_path_in_omega_repo"])
    assert not license_relative.is_absolute()
    assert ".." not in license_relative.parts
    license_unresolved = ROOT.joinpath(*license_relative.parts)
    assert not license_unresolved.is_symlink()
    license_path = license_unresolved.resolve(strict=True)
    assert license_path.is_relative_to(ROOT.resolve())
    license_bytes = license_path.read_bytes()
    assert git_blob_sha1(license_bytes) == manifest["license_git_blob_sha1"]
