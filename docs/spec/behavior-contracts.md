# 行为契约（C）

[← SPEC 索引](../../SPEC.md)

| 编号 | 契约 | 验证 |
| --- | --- | --- |
| C-01 | make_* 建模脚本的 glTF 产物对 .gltf 与 .glb 两种形态都通过结构校验 | `python3 skills/create-3d-model/scripts/gltf_tool.py validate models/<name>.gltf && python3 skills/create-3d-model/scripts/gltf_tool.py validate models/<name>.glb` |
| C-02 | 工具链脚本（gltf_tool / render_gltf / export_mesh / png_util / make_girl_model）以 `skills/create-3d-model/scripts/` 为权威来源；工作区如存在同名副本必须与之同源 | `cmp -s skills/create-3d-model/scripts/<f> scripts/<f>`（两边都存在时） |
| C-03 | 导出的 OBJ 与同目录 .mtl、贴图文件配套可用；FBX 为 ASCII 7.4 单 Mesh，含法线/UV/材质索引 | 用 `render_gltf.py` 读回 OBJ 渲染，与 glTF 版预览轮廓一致 |