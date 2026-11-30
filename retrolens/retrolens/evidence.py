# -*- coding: utf-8 -*-
"""Turn every anchor in a claim into a checkable piece of evidence.

Design rule: an evidence item is either *checkable* (and then it is a hard
yes/no that anyone can reproduce) or explicitly *not checkable here* (no git
history, no test log, offline URL). There is no third "probably fine" state.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from . import facts as facts_mod
from . import util

STRONG = "strong"
WEAK = "weak"


@dataclass
class Evidence:
    kind: str            # file | line_span | commit | url | number
    pointer: str
    ok: object           # True / False / None(=not checkable here)
    detail: str = ""
    strength: str = STRONG

    @property
    def checkable(self) -> bool:
        return self.ok is not None

    def as_dict(self) -> dict:
        return {"kind": self.kind, "pointer": self.pointer,
                "ok": self.ok, "detail": self.detail, "strength": self.strength}


def check_path(inv, root: str, anchor: dict, extra_roots=None) -> Evidence:
    raw = anchor.get("path") or ""
    norm = util.norm_path(raw)
    start, end = anchor.get("start"), anchor.get("end")

    if anchor.get("is_dir") or norm.endswith("/"):
        prefix = norm.rstrip("/") + "/"
        hits = [f for f in inv.files if f.path.startswith(prefix)]
        if hits:
            return Evidence("dir", prefix, True, "目录存在（%d 个文件）" % len(hits), STRONG)
        for base in extra_roots or []:
            if os.path.isdir(os.path.join(base, prefix)):
                return Evidence("dir", prefix, True, "目录存在（证据根 %s）" % base, WEAK)
        return Evidence("dir", prefix, False, "项目中不存在该目录", STRONG)

    info = inv.get(norm)
    if info is None:
        for base in extra_roots or []:
            cand = os.path.join(base, norm)
            if os.path.isfile(cand):
                return Evidence("file", norm, True, "文件存在（证据根 %s）" % base, WEAK)
        return Evidence("file", norm, False, "项目中不存在该文件", STRONG)
    strength = STRONG if inv.exact(norm) else WEAK
    if start:
        total = info.lines
        if total is None:
            return Evidence("line_span", "%s:%s" % (norm, start), None,
                            "二进制文件，无法核对行号", strength)
        if start < 1 or (end or start) > total or (end or start) < start:
            return Evidence("line_span", "%s:%s-%s" % (norm, start, end or start), False,
                            "行号越界（文件共 %d 行）" % total, strength)
        excerpt = util.excerpt(os.path.join(root, info.path), start, end or start, 60)
        detail = "行号有效：%s" % excerpt if excerpt else "行号有效"
        return Evidence("line_span", "%s:%s-%s" % (norm, start, end or start), True,
                        detail, strength)
    detail = "文件存在（%s 行）" % info.lines if info.lines is not None else "文件存在"
    if strength == WEAK:
        detail += "；仅文件名匹配，未给相对路径"
    return Evidence("file", norm, True, detail, strength)


def check_commit(git, sha: str) -> Evidence:
    if git is None or not git.available:
        return Evidence("commit", sha, None, "未找到 git 历史，无法核对提交", WEAK)
    hit = git.find_commit(sha)
    if hit is None:
        return Evidence("commit", sha, False, "git 历史中没有该提交", STRONG)
    return Evidence("commit", sha, True, "%s %s" % (hit["short"], hit["subject"][:48]), STRONG)


def check_url(url: str) -> Evidence:
    return Evidence("url", url, None, "外链需联网人工确认（默认不发起请求）", WEAK)


def check_number(text: str, number: dict, facts: dict, local_lines: int = None) -> Evidence:
    name, actual, reason = facts_mod.resolve_number(text, number, facts, local_lines)
    raw = "%s%s" % (facts_mod._fmt(number.get("value")), number.get("unit") or "")
    if name is None:
        return Evidence("number", raw, None, reason, WEAK)
    ok, detail = facts_mod.compare(number.get("value"), actual)
    if ok is None:
        return Evidence("number", raw, None, detail, WEAK)
    return Evidence("number", "%s (%s)" % (raw, name), ok, detail, STRONG)


def collect(claim, inv, root: str, fact_map: dict, git=None, extra_roots=None) -> list:
    items = []
    local_lines = None
    if len(claim.paths) == 1:
        info = inv.get(claim.paths[0].get("path") or "")
        if info is not None and info.lines is not None:
            local_lines = info.lines
    for a in claim.paths:
        items.append(check_path(inv, root, a, extra_roots))
    for h in claim.hashes:
        items.append(check_commit(git, h))
    for n in claim.numbers:
        items.append(check_number(claim.text, n, fact_map, local_lines))
    for u in claim.urls:
        items.append(check_url(u))
    return items
