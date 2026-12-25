# 红线（R，违反即不予合并）

[← SPEC 索引](../../SPEC.md)

红线写判据不写手段（spec-helper §4.2）：判据 = 可被调用方/门禁检出的可观测性。

| 编号 | 判据式条款 | 事故来源 | 验证方法（可粘贴） |
| --- | --- | --- | --- |
| R-01 | 模型参数只存在于脚本；models/ 产物只读、可再生。判据：任何参数改动必须出现在 scripts 的 diff 中，产物 diff 为空或等于重生成结果 | 手改产物在下次重生成时被静默覆盖 | 重生成后 `cmp -s <旧产物> <新产物>`（参数未变时应相同）；改参数时 `git diff --stat models/` 应为空 |
| R-02 | 共享顶点数组时索引必须按 primitive 重映射为局部下标。判据：glTF 产物通过 validate 的索引范围检查 | 初版共享顶点数组未重映射，validate 报 5 处越界 | `python3 skills/create-3d-model/scripts/gltf_tool.py validate models/<name>.gltf` |
| R-03 | baseColorFactor 不得直接写 sRGB 十六进制原值。判据：材质系数与图集像素的色相差可由 sRGB→线性变换解释 | sRGB 值直接入 baseColorFactor 会导致查看器里过亮 | 检查材质系数等于 `hex_to_linear(目标色)`（见 code-standards 公式） |