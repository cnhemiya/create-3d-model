# 已知限制（KL，有意接受不修）

[← SPEC 索引](../../SPEC.md)

| 编号 | 边界描述 | 为什么接受不修 | 影响范围／绕行方案 | 关联 |
| --- | --- | --- | --- | --- |
| KL-01 | render_gltf.py 仅平直着色预览：无平滑法线、阴影、背面剔除 | 足以校验比例/配色/贴图，最终视觉交给查看器 | 不作为成品视觉参考 | C-01 |
| KL-02 | FBX 导出双形态：`--fbx` 二进制 7.4（Blender 5.x 可导入）；`--fbx-ascii` 旧版 ASCII 7.4（实测 Blender 5.0.1 拒收） | ASCII 形态保留兼容旧管线；二进制形态 2027-01-01 经 bpy 5.0.1 无头导入验证 | 默认走 `--fbx`；仅旧导入器明确要求时才用 `--fbx-ascii` | C-03 |
| KL-03 | models/ 不入库（.gitignore） | 全部产物可由脚本再生 | clone 后跑 make_* 重建 | D-02 |
| KL-04 | downsample_image.py 依赖 Pillow，运行环境未装 | 开发期工具，不进运行时依赖 | `uv run --with pillow` 执行 | D-03 |
| KL-05 | doc_guard.py 未接入 pre-commit/CI | 仓库尚未初始化，无挂点 | 当前手动运行 | OPEN-01 |
| KL-06 | MTL 无粗糙度/金属度通道：OBJ 导出仅 Kd＋map_Kd | MTL 格式限制，无标准通道可写 | Blender 导入 OBJ 粗糙度默认 0.5、与 glTF 0.9 不一致，高光略偏亮；需一致光照表现用 glTF/GLB | C-03 |
| KL-07 | `--fbx-ascii` 形态无材质/贴图（无 Material/Texture/Video 节点）；二进制形态含材质/贴图，但 PBR 仅映射 DiffuseColor（baseColorFactor），粗糙度/金属度未写 | ASCII 旧形态惯例；二进制 PBR 通道未全映射 | 需贴图/材质走二进制形态；粗糙度等以 glTF/GLB 为准（见 KL-06） | C-03 |
