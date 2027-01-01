# 问题台账（OPEN 未收口 / TBD 待取证）

[← SPEC 索引](../../SPEC.md)

状态词只允许：待取证 / 修复中 / ✅ 已修 / 非问题 / 收口（spec-helper §5.7）。

| 编号 | 问题 | 状态（§5.7） | 日期 | 依据（AC/KL/commit＋复验命令） | 关联 |
| --- | --- | --- | --- | --- | --- |
| OPEN-01 | doc_guard 未接入门禁流程（pre-commit/CI） | 修复中 | 2026-12-26 | 仓库未初始化无挂点；接入后复验 `python3 scripts/doc_guard.py && python3 scripts/doc_guard.py --fixtures` | KL-05 |

| 编号 | 待取证事项 | 缺什么条件 | 取证动作（可粘贴命令或步骤） | 取证后出口 |
| --- | --- | --- | --- | --- |
| TBD-01 | FBX 产物未经 Blender/Maya/Unity 实导入验证 | ✅ 已收口（2027-01-01）：二进制 FBX 落地并经 bpy 5.0.1 无头验证——导入 OK、UV 多重集与 glTF 导入 100% 同向、尺寸比 1.0、AtlasMaterial/image0 has_data=True、EEVEE 渲染贴图与朝向正确；ASCII 形态拒收结论转 KL-02／KL-07 | 无需再取证；Maya/Unity 侧未测（KL-02 覆盖） | 收口 |
