#!/usr/bin/env python3
"""通用部署脚本：把本仓库技能整目录复制到代理技能库（幂等）。

用法：
  python3 scripts/deploy_skill.py            # 自动部署到本机已存在的候选技能目录
  python3 scripts/deploy_skill.py <目标>     # 部署到指定技能目录（其他代理宿主）

行为：先删旧副本再整目录复制（幂等）；部署后校验目标 SKILL.md 存在并打印落点；
候选目录都不存在时退出码 2 并提示指定路径。副本是快照而非源：技能改动后须重跑同步。
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "create-3d-model"

#: 本机候选技能库目录（按宿主文档增删）
CANDIDATES = [
    Path.home() / ".dsh" / "skills",
    Path.home() / ".config" / "opencode" / "skills",
]


def deploy(target: Path) -> bool:
    """整目录复制技能到目标技能库；返回校验是否通过。"""
    dest = target / SKILL.name
    if dest.exists():
        shutil.rmtree(dest)  # 先删旧副本，保证幂等
    target.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL, dest)
    ok = (dest / "SKILL.md").exists()
    suffix = "" if ok else "（警告：目标缺 SKILL.md）"
    print(f"已部署: {dest}{suffix}")
    return ok


def main() -> int:
    """入口：无参扫候选目录，有参部署到指定目录。"""
    if not SKILL.exists():
        print(f"技能源目录不存在: {SKILL}", file=sys.stderr)
        return 1
    args = sys.argv[1:]
    if args:
        return 0 if deploy(Path(args[0]).expanduser()) else 1
    deployed = 0
    failed = 0
    for candidate in CANDIDATES:
        if not candidate.is_dir():
            print(f"候选不存在，跳过: {candidate}")
            continue
        try:
            if deploy(candidate):
                deployed += 1
        except OSError as exc:
            failed += 1
            print(f"部署失败: {candidate}: {exc}", file=sys.stderr)
    if deployed == 0 and failed == 0:
        print(
            "候选技能目录都不存在，请指定目标技能目录：\n"
            "  python3 scripts/deploy_skill.py <技能目录>",
            file=sys.stderr,
        )
        return 2
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
