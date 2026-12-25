# 问题台账（OPEN 未收口 / TBD 待取证）

[← SPEC 索引](../../SPEC.md)

状态词只允许：待取证 / 修复中 / ✅ 已修 / 非问题 / 收口（spec-helper §5.7）。

| 编号 | 问题 | 状态（§5.7） | 日期 | 依据（AC/KL/commit＋复验命令） | 关联 |
| --- | --- | --- | --- | --- | --- |
| OPEN-01 | doc_guard 未接入门禁流程（pre-commit/CI） | 修复中 | 2026-12-26 | 仓库未初始化无挂点；接入后复验 `python3 scripts/doc_guard.py && python3 scripts/doc_guard.py --fixtures` | KL-05 |

| 编号 | 待取证事项 | 缺什么条件 | 取证动作（可粘贴命令或步骤） | 取证后出口 |
| --- | --- | --- | --- | --- |
| TBD-01 | FBX 产物未经 Blender/Maya/Unity 实导入验证 | 缺三维软件环境 | 在 Blender 导入 models/chibi_girl.fbx，核对网格/UV/材质 | 转 AC／KL 或关闭 |