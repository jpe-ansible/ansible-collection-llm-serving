"""Shared Hub file-tree helpers for model trial filters."""

from __future__ import annotations

from typing import Any


def _path(file: dict[str, Any]) -> str:
    return str(file.get("path", file.get("rfilename", "")))


def sized_files(tree: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for item in tree:
        name = _path(item)
        size = item.get("size")
        if not name or not isinstance(size, int) or size < 0:
            raise ValueError("Hub file metadata must include each path and a non-negative size")
        if name in result:
            raise ValueError(f"Hub file tree contains duplicate path {name!r}")
        result[name] = {"path": name, "size": size}
        commit = item.get("last_commit")
        if isinstance(commit, dict) and commit.get("date"):
            result[name]["last_commit_date"] = commit["date"]
    if not result:
        raise ValueError("Hub returned an empty model file tree")
    return result


def metadata_paths(files: dict[str, dict[str, Any]]) -> list[str]:
    return sorted(
        name
        for name, file in files.items()
        if file["size"] <= 64 * 1024 * 1024
        and not name.lower().endswith((".gguf", ".safetensors", ".bin", ".pt", ".pth"))
        and not name.startswith(".gitattributes")
    )
