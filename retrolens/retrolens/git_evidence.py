# -*- coding: utf-8 -*-
"""Git history as a fact source.

Only `git log` is used - no plumbing, no libgit2, no network. If git is
missing or the folder is not a repository, the whole layer degrades to
"not available" and every commit claim becomes *unverifiable* instead of
being silently marked wrong.
"""
from __future__ import annotations

import os
import subprocess


class GitHistory:
    def __init__(self, root: str, limit: int = 500):
        self.root = root
        self.limit = limit
        self.available = False
        self.commits = []
        self.error = ""
        self.dirty = None
        self._load()

    def _git(self, *args):
        try:
            out = subprocess.run(
                ["git"] + list(args), cwd=self.root,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=20, check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            self.error = str(exc)
            return None
        if out.returncode != 0:
            self.error = out.stderr.decode("utf-8", "replace").strip()[:200]
            return None
        return out.stdout.decode("utf-8", "replace")

    def _load(self):
        if not os.path.isdir(os.path.join(self.root, ".git")):
            self.error = "no .git directory"
            return
        fmt = "%H%x09%h%x09%ad%x09%an%x09%s"
        text = self._git("log", "--no-merges", "--date=short",
                         "--pretty=format:" + fmt, "-n", str(self.limit))
        if text is None:
            return
        for line in text.splitlines():
            parts = line.split("\t")
            if len(parts) < 5:
                continue
            self.commits.append({
                "sha": parts[0], "short": parts[1], "date": parts[2],
                "author": parts[3], "subject": parts[4],
            })
        self.available = True
        status = self._git("status", "--porcelain")
        self.dirty = bool(status.strip()) if status is not None else None

    def find_commit(self, prefix: str):
        prefix = (prefix or "").lower()
        if len(prefix) < 4:
            return None
        for c in self.commits:
            if c["sha"].startswith(prefix):
                return c
        return None

    def facts(self) -> dict:
        if not self.available or not self.commits:
            return {}
        dates = sorted(c["date"] for c in self.commits)
        out = {
            "git.commits": len(self.commits),
            "git.first_date": dates[0],
            "git.last_date": dates[-1],
            "git.authors": sorted({c["author"] for c in self.commits}),
        }
        if self.dirty is not None:
            out["git.dirty"] = self.dirty
        return out
