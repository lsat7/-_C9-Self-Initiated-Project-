# -*- coding: utf-8 -*-
"""Shared helpers: path normalisation, tolerant reading, line arithmetic.

Zero third-party dependencies by design: the tool must run on a bare
Python 3.8+ interpreter, because the people who need it are usually on
a locked-down machine at the end of a project.
"""
from __future__ import annotations

import hashlib
import os
import re

TEXT_ENCODINGS = ("utf-8-sig", "utf-8", "gb18030")
_BACKTICK = "`'\"\u2018\u2019\u201c\u201d"


def norm_path(raw: str) -> str:
    """Normalise a path written by a human into a repo-relative lookup key."""
    p = (raw or "").strip().strip(_BACKTICK).strip()
    p = p.replace("\\", "/")
    p = re.sub(r"/{2,}", "/", p)
    p = re.sub(r"^(\./)+", "", p)
    if len(p) > 1 and p.endswith("/"):
        p = p[:-1]
    return p


def read_text(path: str, limit: int = None) -> str:
    """Read a text file without exploding on mixed encodings."""
    with open(path, "rb") as fh:
        data = fh.read() if limit is None else fh.read(limit)
    for enc in TEXT_ENCODINGS:
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def looks_binary(data: bytes) -> bool:
    return b"\x00" in data[:4096]


def count_lines(text: str) -> int:
    if text == "":
        return 0
    n = text.count("\n")
    if not text.endswith("\n"):
        n += 1
    return n


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def line_count(path: str) -> int:
    """Line count that degrades to None for binary or unreadable files."""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    if looks_binary(data):
        return None
    return count_lines(read_text(path))


def excerpt(path: str, start: int, end: int = None, width: int = 120) -> str:
    """Return a one-line excerpt of a file span, for the evidence table."""
    try:
        text = read_text(path)
    except OSError:
        return ""
    lines = text.splitlines()
    end = end or start
    if start < 1 or start > len(lines):
        return ""
    seg = " / ".join(x.strip() for x in lines[start - 1:end] if x.strip())
    seg = re.sub(r"\s+", " ", seg)
    return seg[:width] + ("…" if len(seg) > width else "")


def pct(part: int, whole: int) -> float:
    if whole <= 0:
        return 0.0
    return round(100.0 * part / whole, 1)


def ensure_dir(path: str) -> str:
    d = os.path.dirname(os.path.abspath(path))
    if d and not os.path.isdir(d):
        os.makedirs(d)
    return path
