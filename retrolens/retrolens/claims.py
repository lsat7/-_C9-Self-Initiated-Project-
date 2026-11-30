# -*- coding: utf-8 -*-
"""Split a written retrospective into atomic, checkable claims.

A claim is one bullet (or one sentence-like paragraph line) plus the
*anchors* it uses to point at reality: file paths, line ranges, commit
hashes, URLs, quantities. Anchors are extracted mechanically; deciding
whether they hold up is the job of :mod:`retrolens.verify`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

FENCE_RE = re.compile(r"^\s*(```|~~~)")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s")
BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d{1,2}[.)])\s+(.*)$")
TABLE_RE = re.compile(r"^\s*\|")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$")
CELL_SPLIT = re.compile(r"(?<!\\)\|")
HR_RE = re.compile(r"^\s*([-*_])\1{2,}\s*$")
LABEL_ONLY_RE = re.compile(r"[:：]\s*$")

PATH_TOKEN = re.compile(
    r"(?<![\w/\\.\-])"
    r"((?:[A-Za-z]:[\\/])?(?:[\w\-.]+[\\/])*[\w\-.]+\.([A-Za-z][A-Za-z0-9]{0,7}))"
    r"(?![A-Za-z0-9])"
)
DIR_TOKEN = re.compile(
    r"(?<![\w/\\.:\-])((?:[\w\-.]{2,}/)+)(?=[\s`'\"，。；、）)]|$)"
)
LINE_SUFFIX = re.compile(r"^(?::(\d+)(?:[-~](\d+))?|#L(\d+)(?:-L?(\d+))?)")
NUM_UNIT = re.compile(
    r"(?<![\w.])(\d+(?:\.\d+)?)\s*"
    r"(个|次|条|份|人|行|页|周|天|小时|%|files?|tests?|commits?|lines?|items?|users?)",
    re.IGNORECASE,
)
HASH_RE = re.compile(r"(?<![0-9A-Za-z])([0-9a-f]{7,40})(?![0-9A-Za-z])")
URL_RE = re.compile(r"https?://[^\s<>)\]}\u3001\uff0c\u3002\uff1b]+")
BACKTICK_RE = re.compile(r"`([^`\n]{2,120})`")

BAD_EXT = {"g", "e", "i", "o", "a", "s", "d", "c", "h"}

KIND_RULES = (
    ("public", ("公开", "发布", "推送", "上线", "链接", "群内", "github", "deploy", "publish")),
    ("test", ("测试", "用例", "回归", "通过", "断言", "unittest", "pytest", "test")),
    ("fix", ("修复", "解决", "修好", "根因", "排障", "bug", "回滚", "修正")),
    ("metric", ("覆盖", "率", "得分", "评分", "耗时", "下降", "提升", "%", "tok/s", "毫秒")),
    ("motivation", ("动力", "热情", "状态", "疲惫", "拖延")),
    ("learning", ("学到", "教训", "结论", "发现", "认识到", "反思")),
    ("delivery", ("交付", "产出", "完成", "实现", "新增", "输出", "写成", "做出")),
)

# Words that carry no checkable content on their own.
# 被当作反例/示例引用的句子不是作者的断言，不能拿去打分
EXAMPLE_MARKER = re.compile(r"反例|示例|举例|例如|比如|误判成|判成|曾经把|错判")

PLAN_SECTION = re.compile(r"计划|下周|待办|next|todo|plan", re.IGNORECASE)

VAPOR_MARKERS = (
    "显著", "大幅", "全面", "非常", "极大", "完美", "彻底", "深入", "充分",
    "良好", "优秀", "较好地", "明显", "丰富", "扎实", "有力的", "进一步完善",
    "基本完成", "基本达到", "大体上", "大致", "差不多", "较好", "不错", "有效地",
    "成功地", "较为", "相对完善", "极大提升", "整体顺畅", "质量提升",
    "somewhat", "significantly", "greatly", "robust", "comprehensive",
)


@dataclass
class Claim:
    id: str
    line: int
    text: str
    kind: str = "other"
    section: str = ""
    is_plan: bool = False
    is_example: bool = False
    is_table: bool = False
    paths: list = field(default_factory=list)      # [{path, start, end}]
    hashes: list = field(default_factory=list)
    urls: list = field(default_factory=list)
    numbers: list = field(default_factory=list)    # [{value, unit}]
    evidence: list = field(default_factory=list)   # filled by verify
    verdict: str = "UNCHECKED"
    note: str = ""

    @property
    def artifact_anchored(self) -> bool:
        """是否引用了"东西"（文件/目录/提交/外链），而不只是说了个数字。"""
        return bool(self.paths or self.hashes or self.urls)

    @property
    def has_anchor(self) -> bool:
        return bool(self.paths or self.hashes or self.urls or self.numbers)

    @property
    def vapor(self) -> bool:
        low = self.text.lower()
        return any(m in low for m in VAPOR_MARKERS) and not self.numbers

    def as_dict(self) -> dict:
        return {
            "id": self.id, "line": self.line, "text": self.text, "kind": self.kind,
            "section": self.section, "is_plan": self.is_plan,
            "is_example": self.is_example, "is_table": self.is_table,
            "paths": self.paths, "hashes": self.hashes, "urls": self.urls,
            "numbers": self.numbers, "verdict": self.verdict, "note": self.note,
            "evidence": self.evidence,
        }


def strip_emphasis(text: str) -> str:
    """去掉 **粗体** / __粗体__，保留反引号（它标记的是代码，有用）。"""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"__(.+?)__", r"\1", text)
    return text.strip()


def classify(text: str) -> str:
    low = text.lower()
    for kind, words in KIND_RULES:
        if any(w.lower() in low for w in words):
            return kind
    return "other"


def _extract_paths(text: str, taken: list) -> list:
    out = []
    for m in DIR_TOKEN.finditer(text):
        raw = m.group(1)
        if "http" in raw or raw.startswith("//"):
            continue
        out.append({"path": raw.rstrip("/") + "/", "start": None, "end": None, "is_dir": True})
        taken.append((m.start(), m.end()))
    for m in PATH_TOKEN.finditer(text):
        if any(a <= m.start() and m.end() <= b for a, b in taken):
            continue
        raw, ext = m.group(1), m.group(2).lower()
        if len(ext) < 2 or ext in BAD_EXT:
            continue
        tail = text[m.end(1):m.end(1) + 12]
        start = end = None
        sm = LINE_SUFFIX.match(tail)
        if sm:
            start = int(sm.group(1) or sm.group(3))
            end = int(sm.group(2) or sm.group(4) or start)
        out.append({"path": raw, "start": start, "end": end})
        taken.append((m.start(), m.end()))
    return out


def _extract_numbers(text: str) -> list:
    out = []
    for m in NUM_UNIT.finditer(text):
        out.append({"value": float(m.group(1)), "unit": (m.group(2) or "").lower(),
                    "at": m.start()})
    return out


def _extract_hashes(text: str, taken: list) -> list:
    out = []
    for m in HASH_RE.finditer(text):
        span = (m.start(1), m.end(1))
        if any(a <= span[0] and span[1] <= b for a, b in taken):
            continue
        val = m.group(1)
        if not any(ch.isdigit() for ch in val):
            continue
        if len(val) >= 12 or len(set(val)) > 3:  # discard deadbeef-ish noise
            out.append(val)
    return out


def parse_claim_text(text: str) -> dict:
    taken = []
    paths = _extract_paths(text, taken)
    urls = URL_RE.findall(text)
    numbers = _extract_numbers(text)
    hashes = _extract_hashes(text, taken)
    return {"paths": paths, "urls": urls, "numbers": numbers, "hashes": hashes}


def _table_cells(raw: str) -> list:
    """把 `| a | b |` 拆成 ["a", "b"]，支持转义竖线。"""
    body = raw.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    cells = [c.strip().replace("\\|", "|") for c in CELL_SPLIT.split(body)]
    return [c for c in cells if c]


def _table_block(lines: list, start: int) -> tuple:
    """吞掉从 start 开始的整张表，返回 ([(行号, 文本)], 下一行下标)。

    表头（第二行是分隔行时）跳过；分隔行跳过；其余每行是一条断言。
    有些复盘把证据全写在表格里——不读表格，就等于没读这份复盘。
    """
    block, i = [], start
    while i < len(lines) and lines[i].strip().startswith("|"):
        block.append((i + 1, lines[i]))
        i += 1
    rows = [(n, r) for n, r in block if not TABLE_SEP.match(r)]
    if len(block) >= 2 and TABLE_SEP.match(block[1][1]) and rows:
        rows = rows[1:]
    out = []
    for n, raw in rows:
        text = strip_emphasis("；".join(_table_cells(raw)))
        if len(text) >= 4:
            out.append((n, text))
    return out, i


def split_claims(markdown: str, min_len: int = 4) -> list:
    """Extract claims from markdown.

    跳过标题与代码块；表格的每个数据行算一条断言（用「；」合并单元格）；
    列表项与句末带标点的段落行是普通断言；无空行的续行并回上一条。
    """
    lines = markdown.splitlines()
    claims = []
    in_fence = False
    counter = 0
    section = ""
    prev_blank = True
    i = 0
    while i < len(lines):
        raw = lines[i]
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            i += 1
            continue
        if in_fence:
            i += 1
            continue
        if not raw.strip():
            prev_blank = True
            i += 1
            continue
        if HEADING_RE.match(raw):
            section = raw.strip().lstrip("#").strip()
            i += 1
            continue
        if HR_RE.match(raw):
            i += 1
            continue
        if TABLE_RE.match(raw):
            rows, nxt = _table_block(lines, i)
            for line_no, text in rows:
                counter += 1
                claims.append(Claim(
                    id="C%02d" % counter, line=line_no, text=text,
                    kind=classify(text), section=section,
                    is_plan=bool(PLAN_SECTION.search(section)),
                    is_example=bool(EXAMPLE_MARKER.search(text)),
                    is_table=True, **parse_claim_text(text),
                ))
            prev_blank = True
            i = nxt
            continue

        body = None
        m = BULLET_RE.match(raw)
        if m:
            body = m.group(1).strip()
        else:
            stripped = raw.strip()
            if stripped.startswith((">", "!")):
                prev_blank = False
                i += 1
                continue
            # 手工折行的续行：紧跟上一行且中间没有空行 → 并回上一条断言
            if not prev_blank and claims and len(stripped) >= 4:
                merged = claims[-1].text + stripped
                claims[-1].text = merged
                for key, val in parse_claim_text(merged).items():
                    setattr(claims[-1], key, val)
                prev_blank = False
                i += 1
                continue
            if len(stripped) < 12 or not stripped.endswith(("\u3002", ".", "\uff1b", ";")):
                prev_blank = False
                i += 1
                continue
            body = stripped

        body = strip_emphasis(body)
        prev_blank = False
        if body and len(body) >= min_len and not LABEL_ONLY_RE.search(body):
            counter += 1
            claims.append(Claim(
                id="C%02d" % counter, line=i + 1, text=body,
                kind=classify(body), section=section,
                is_plan=bool(PLAN_SECTION.search(section)),
                is_example=bool(EXAMPLE_MARKER.search(body)),
                **parse_claim_text(body),
            ))
        i += 1
    return claims


def stats(claims: list) -> dict:
    by_kind = {}
    for c in claims:
        by_kind[c.kind] = by_kind.get(c.kind, 0) + 1
    return {
        "claims.count": len(claims),
        "claims.with_anchor": sum(1 for c in claims if c.has_anchor),
        "claims.by_kind": dict(sorted(by_kind.items(), key=lambda kv: -kv[1])),
    }
