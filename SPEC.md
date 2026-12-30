# SPEC 索引

## 编号 → 文件

| 前缀 | 定义文件 | 说明 |
| --- | --- | --- |
| C | docs/spec/behavior-contracts.md | 对外契约 |
| AC | docs/spec/behavior-changes.md | 已接受的对外变更 |
| KL | docs/spec/known-limitations.md | 有意不修 |
| OPEN | docs/spec/issue-ledger.md | 未收口 |
| TBD | docs/spec/issue-ledger.md | 待取证 |
| R | docs/spec/security-redlines.md | 红线 |
| D | docs/spec/decision-ledger.md | 决策台账 |

## 编号别名映射

无。

## 分册地图

| 分册 | 何时读 |
| --- | --- |
| docs/spec/code-standards.md | 写/改任何脚本前 |
| docs/spec/git-workflow.md | 提交/发版/打 tag/推送前 |
| docs/spec/behavior-contracts.md | 改输出格式、导出管线前 |
| docs/spec/behavior-changes.md | 登记对外行为变更时 |
| docs/spec/known-limitations.md | 判断"这是不是 bug"前 |
| docs/spec/issue-ledger.md | 会话开始查未收口项 |
| docs/spec/security-redlines.md | 提交红线相关改动前 |
| docs/spec/decision-ledger.md | 查"为什么这么定"时 |
| docs/manual/manual.zh_CN.md · manual.en.md | 操作手册：部署/命令/编辑配方/排错 |
| docs/changelog/changelog-v<semver>.md | 查某版本改了什么（一版一文件） |

## 当前基线

- 版本：0.1.5（tag v0.1.5；取数：`git describe --tags 2>/dev/null || git rev-parse --short HEAD`）
- 文档自检：`python3 scripts/doc_guard.py` 全 0；负向夹具 `python3 scripts/doc_guard.py --fixtures` 全符合期望

## 维护规约

- 条目由 AI 负责新增/更新状态/清死链；人类做裁决与验收。
- AC 两段式：先登记（已登记）再改代码，生效复验后置已接受。
- OPEN 收口四出口：✅ 已修 / 转 KL / 转 AC / 非问题；TBD 取证后转 AC/KL 或关闭。
- 状态词只用：待取证 / 修复中 / ✅ 已修 / 非问题 / 收口 / 已登记 / 已接受 / 有意不修 / 已废止。
- 编号取下一个未用号，已关闭编号永不复用；同一编号只在其定义文件出现一次。
- 文档只描述已验证事实；未复验写"修复中"。
