# -*- coding: utf-8 -*-
"""Inventory of everything a claim can point at.

The inventory is deliberately dumb: it records what exists, how big it is,
and how many lines it has. No interpretation happens here, so every later
verdict can be traced back to a fact that any reviewer can re-compute with
two shell commands.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timezone

from . import util

SKIP_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", "node_modules", ".venv", "venv",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".idea", ".vscode",
    ".tox", "dist", "build", ".eggs", "site-packages",
}
MAX_BYTES_FOR_LINES = 2 * 1024 * 1024


@dataclass
class FileInfo:
    path: str
    size: int
    ext: str
    lines: int = None
    sha256: str = None

    def as_dict(self) -> dict:
        d = {"path": self.path, "size": self.size, "ext": self.ext, "lines": self.lines}
        if self.sha256:
            d["sha256"] = self.sha256
        return d


@dataclass
class Inventory:
    root: str
    files: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    generated_at: str = ""
    truncated: bool = False
    _index: dict = field(default_factory=dict, repr=False)
    _base: dict = field(default_factory=dict, repr=False)

    def build_index(self) -> "Inventory":
        self._index, self._base = {}, {}
        for f in self.files:
            self._index[util.norm_path(f.path)] = f
            self._base.setdefault(f.path.split("/")[-1], f)
        return self

    def get(self, raw_path: str) -> FileInfo:
        """Look up by repo-relative path, then by basename as a fallback.

        Basename fallback exists because people write `verify.py` in an AAR
        far more often than `retrolens/verify.py`; a basename hit is recorded
        as a partial match by the evidence layer, never as a full one.
        """
        if not self._index:
            self.build_index()
        key = util.norm_path(raw_path)
        if key in self._index:
            return self._index[key]
        return self._base.get(key.split("/")[-1])

    def exact(self, raw_path: str) -> bool:
        if not self._index:
            self.build_index()
        return util.norm_path(raw_path) in self._index

    def summary(self) -> dict:
        total_size = sum(f.size for f in self.files)
        loc = sum(f.lines or 0 for f in self.files)
        by_ext = {}
        for f in self.files:
            e = f.ext or "(none)"
            by_ext[e] = by_ext.get(e, 0) + 1
        return {
            "files.count": len(self.files),
            "files.bytes": total_size,
            "loc.total": loc,
            "files.by_ext": dict(sorted(by_ext.items(), key=lambda kv: -kv[1])),
        }


def scan(root: str, with_hash: bool = False, max_files: int = 50000) -> Inventory:
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        raise FileNotFoundError("not a directory: %s" % root)
    inv = Inventory(root=root, generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    for dirpath, dirnames, filenames in os.walk(root):
        # 只跳过 .git/.hg/.svn 本体，别把 .github 一起误杀
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            try:
                size = os.path.getsize(full)
            except OSError:
                inv.skipped.append(rel)
                continue
            ext = os.path.splitext(name)[1].lower().lstrip(".")
            lines = None
            if size <= MAX_BYTES_FOR_LINES:
                lines = util.line_count(full)
            inv.files.append(FileInfo(
                path=rel, size=size, ext=ext, lines=lines,
                sha256=util.sha256_file(full) if with_hash else None,
            ))
            if len(inv.files) >= max_files:
                inv.truncated = True
                return inv.build_index()
    return inv.build_index()


def to_dict(inv: Inventory) -> dict:
    return {
        "schema": "retrolens.inventory/1",
        "root": inv.root,
        "generated_at": inv.generated_at,
        "truncated": inv.truncated,
        "summary": inv.summary(),
        "files": [f.as_dict() for f in inv.files],
        "skipped": inv.skipped,
    }
