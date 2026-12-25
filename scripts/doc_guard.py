#!/usr/bin/env python3
"""文档自检门禁（spec-helper §7 的最小实现，纯标准库）。

快检（§7.1）：死链、文字死链（反引号 .md 名）、悬空编号、重复定义、版本一致。
结构检查（§7.2）：回索引页眉、状态词合规、必填字段非空。

用法：
  python3 scripts/doc_guard.py            # 扫全仓 .md，有问题退出码 1
  python3 scripts/doc_guard.py --fixtures # 跑负向夹具，全部符合期望才退 0
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "scripts" / "doc_guard_fixtures"

#: 编号前缀（与 SPEC.md 索引一致；长前缀在前避免子串误配）
PREFIXES = ("OPEN", "TBD", "AC", "KL", "C", "D", "R")
NUM_RE = re.compile(r"(?<![A-Za-z-])(?:" + "|".join(PREFIXES) + r")-\d{2}(?!\d)")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
BACKTICK_MD_RE = re.compile(r"`([^`\n]+\.md)`")
FENCE_RE = re.compile(r"```.*?```|~~~.*?~~~", re.S)
STATUS_WORDS = {
    "待取证",
    "修复中",
    "✅ 已修",
    "非问题",
    "收口",
    "已登记",
    "已接受",
    "有意不修",
    "已废止",
}
#: 各前缀定义行的必填单元格下标（split('|') 后的索引）
REQUIRED_CELLS = {
    "C": [1, 2],
    "AC": [1, 2, 3, 4],
    "KL": [1, 2, 3],
    "OPEN": [1, 2, 4],
    "TBD": [1, 2, 3],
    "R": [1, 2, 3],
    "D": [1, 2, 3, 5],
}


def strip_fences(text: str) -> str:
    """剔除代码围栏内容（围栏内的编号/链接不是事实）。"""
    return FENCE_RE.sub("", text)


def repo_md_files() -> list[Path]:
    """全仓待扫 .md（排除夹具目录与隐藏目录）。"""
    out: list[Path] = []
    for p in sorted(ROOT.rglob("*.md")):
        rel = p.relative_to(ROOT)
        if rel.parts[0].startswith(".") or "__pycache__" in rel.parts:
            continue
        if rel.parts[:2] == ("scripts", "doc_guard_fixtures"):
            continue
        out.append(p)
    return out


def all_basenames() -> set[str]:
    """仓内全部文件名（供文字死链比对）。"""
    return {
        p.name for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
    }


def definition_cells(line: str) -> tuple[str, list[str]] | None:
    """识别编号定义行：表格首列或标题；返回 (编号, 单元格列表)。"""
    stripped = line.strip()
    cells: list[str] | None = None
    if stripped.startswith("|"):
        cells = [c.strip() for c in stripped.strip("|").split("|")]
    else:
        m = re.match(r"^#+\s*((?:OPEN|TBD|AC|KL|C|D|R)-\d{2})\b", stripped)
        if m:
            return m.group(1), [m.group(1)]
    if not cells:
        return None
    num = cells[0] if cells else ""
    if NUM_RE.fullmatch(num):
        return num, cells
    return None


def scan(files: list[Path]) -> dict[str, list[str]]:
    """对给定 .md 集合跑全部检查；返回 检查名 -> 问题描述列表。"""
    issues: dict[str, list[str]] = {
        k: []
        for k in (
            "dead-link",
            "textual-dead-link",
            "dangling-ref",
            "duplicate-def",
            "version-consistency",
            "back-index-header",
            "status-word",
            "required-fields",
        )
    }
    names = all_basenames()
    defined: dict[str, list[str]] = {}
    for path in files:
        rel = path.relative_to(ROOT)
        text = strip_fences(path.read_text(encoding="utf-8"))
        # 1 死链
        for target in MD_LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "#")):
                continue
            if not (path.parent / target.split("#")[0]).exists():
                issues["dead-link"].append(f"{rel}: 链接目标不存在 {target}")
        # 2 文字死链
        for token in BACKTICK_MD_RE.findall(text):
            token = token.strip()
            if "/" in token:
                ok = (ROOT / token).exists()
            else:
                ok = token in names
            if not ok:
                issues["textual-dead-link"].append(f"{rel}: 反引号 .md 不存在 {token}")
        # 3 编号定义收集
        for line in text.splitlines():
            d = definition_cells(line)
            if d:
                defined.setdefault(d[0], []).append(str(rel))
        # 6 回索引页眉
        if rel.parts[:2] == ("docs", "spec") and "](../../SPEC.md)" not in text:
            issues["back-index-header"].append(f"{rel}: 缺回索引页眉")
        # 7 状态词 / 8 必填字段
        for line in text.splitlines():
            d = definition_cells(line)
            if not d:
                continue
            num, cells = d
            prefix = num.split("-")[0]
            if prefix == "OPEN" and len(cells) > 2:
                if cells[2] not in STATUS_WORDS:
                    issues["status-word"].append(
                        f"{rel}: {num} 状态词非法 {cells[2]!r}"
                    )
            for idx in REQUIRED_CELLS.get(prefix, []):
                if idx < len(cells) and not cells[idx]:
                    issues["required-fields"].append(
                        f"{rel}: {num} 必填单元格 #{idx} 为空"
                    )
    # 4 重复定义
    for num, where in defined.items():
        if len(set(where)) > 1:
            for w in sorted(set(where)):
                issues["duplicate-def"].append(f"{w}: {num} 重复定义")
    # 3 悬空编号（引用了但无处定义；夹具模式下 AC-9999 等按此报出）
    defined_nums = set(defined)
    for path in files:
        rel = path.relative_to(ROOT)
        text = strip_fences(path.read_text(encoding="utf-8"))
        for num in set(NUM_RE.findall(text)):
            if num not in defined_nums:
                issues["dangling-ref"].append(f"{rel}: 编号 {num} 被引用但未定义")
    # 5 版本一致
    version_file = ROOT / "VERSION"
    spec = ROOT / "SPEC.md"
    if version_file.exists() and spec.exists():
        declared = re.search(
            r"- 版本：\s*(\d+\.\d+\.\d+)", spec.read_text(encoding="utf-8")
        )
        actual = version_file.read_text(encoding="utf-8").strip()
        if not declared:
            issues["version-consistency"].append("SPEC.md 缺『- 版本：』基线行")
        elif declared.group(1) != actual:
            issues["version-consistency"].append(
                f"VERSION={actual} 与 SPEC.md 声明 {declared.group(1)} 不一致"
            )
    return issues


def run_fixtures() -> int:
    """负向验证：每个夹具文件必须恰好命中期望的检查项（§7.4）。"""
    manifest = json.loads((FIXTURES / "fixtures.json").read_text(encoding="utf-8"))
    fixture_files = [FIXTURES / m["file"] for m in manifest]
    issues = scan(fixture_files)
    fired: dict[str, set[str]] = {m["file"]: set() for m in manifest}
    for check, msgs in issues.items():
        for msg in msgs:
            name = Path(msg.split(":", 1)[0]).name
            if name in fired:
                fired[name].add(check)
    bad = 0
    for m in manifest:
        expected = set(m["expect"])
        got = fired[m["file"]]
        if expected != got:
            bad += 1
            print(f"[夹具不符] {m['file']}: 期望 {sorted(expected)} 实际 {sorted(got)}")
        else:
            print(f"[夹具通过] {m['file']}: {sorted(got)}")
    return 1 if bad else 0


def main() -> int:
    """入口：默认全仓快检，--fixtures 跑负向夹具。"""
    ap = argparse.ArgumentParser(description="文档自检门禁")
    ap.add_argument("--fixtures", action="store_true", help="跑负向夹具")
    args = ap.parse_args()
    if args.fixtures:
        return run_fixtures()
    issues = scan(repo_md_files())
    total = 0
    for check, msgs in issues.items():
        total += len(msgs)
        for msg in msgs:
            print(f"[{check}] {msg}")
    print(f"doc_guard: {total} 个问题" if total else "doc_guard: 全 0")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
