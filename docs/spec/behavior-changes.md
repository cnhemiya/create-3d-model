# 已接受的对外行为变更（AC）

[← SPEC 索引](../../SPEC.md)

> 登记格式见 spec-helper §4.1（影响接口/变更前/变更后/破坏点，四段缺一不算登记）；
> 状态两段式：已登记 → 已接受（§5.2，置位归人裁决）。

| 编号 | 影响接口 | 变更前 | 变更后 | 破坏点 | 关联 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| AC-01 | `skills/create-3d-model/scripts/make_girl_model.py`（脚本文件名与调用路径） | 生成脚本名为 `make_girl_model.py`，glTF `asset.generator` 字段为 `make_girl_model.py` | 更名 `make_3d_model.py`；README×2 / AGENTS / SKILL / 双语手册 / code-standards / behavior-contracts（C-02）引用同步更新；`asset.generator` 同步更新 | 按旧路径调用者、复制配方指向旧名；自查：`grep -rn make_girl_model --include='*.md' --include='*.py' .`（仅允许 changelog-v0.1.0 历史记录残留） | C-02 | 已接受（2026-12-27，人裁决；复验：doc_guard 全 0＋validate 双形态通过＋旧名残留自查通过） |
| AC-02 | `skills/create-3d-model/scripts/export_mesh.py`（OBJ `vt` 输出）与 `render_gltf.py`（OBJ 读回） | OBJ `vt` 原样抄 glTF TEXCOORD_0（uv 原点左上），Blender 导入 OBJ 上下翻转、图集图块行错位；render_gltf 读 `vt` 原样入库 | 导出写 `1 - v` 对齐 OBJ 规范（原点左下）；render_gltf 读 `vt` 时翻转 v 补偿（本渲染器按 glTF 约定自上而下采样） | 假定「vt == glTF uv」的消费者；旧版 render_gltf 读新 OBJ 会上下翻、新版读旧 OBJ 同；自查：重导出读回，预览与 glTF 版同向同色 | C-03 | 已接受（2027-01-01，人裁决；补登记后复验：`.verify/` chibi_obj_preview 与 chibi_glb_preview 同向同色一致） |
| AC-03 | `skills/create-3d-model/scripts/make_3d_model.py`（模板 glTF 材质结构与盒几何） | 模板 `baseColorTexture` 写材质顶层（Blender 导入回退白色 factor → 白模）；`add_box` 六面共享 8 顶点逐面覆写 uv 互串 | 贴图引用移入 `pbrMetallicRoughness` 内部；`add_box` 改每面独立 4 顶点（每盒 24 顶点）；模板产物重生成（7827 顶点／14512 三角形） | 旧模板产物在 Blender 呈白模；顶点计数基线变化；自查：validate 双形态通过＋预览自检无互串＋bpy 无头复核节点树（Image has_data、Base Color 链接 TexImage） | C-01 | 已接受（2027-01-01，人裁决；补登记后复验：validate 双形态通过＋预览自检通过＋bpy 节点树复核通过） |
| AC-04 | `skills/create-3d-model/scripts/export_mesh.py`（`--fbx` 输出格式） | `--fbx` 输出 ASCII FBX 7.4（无材质/贴图；Blender 5.x 拒收） | `--fbx` 输出二进制 FBX 7.4：Material/Texture/Video 节点＋同目录相对路径贴图、Z-up 坐标（(x,y,z)→(x,−z,y)）、UV 写 1−v（FBX 导入器不翻 v）、恒等旋转；旧 ASCII 移至 `--fbx-ascii` | 解析 ASCII FBX 的调用者改走 `--fbx-ascii` 或二进制解析；自查：bpy 5.0.1 无头导入，UV/尺寸/贴图链接与 glTF 导入一致 | C-03 | 已接受（2027-01-01，人裁决；复验：`.verify/chibi_bin.fbx` bpy 5.0.1 无头导入——UV 100% 同向、尺寸比 1.0、贴图链接生效、EEVEE 渲染正确） |
