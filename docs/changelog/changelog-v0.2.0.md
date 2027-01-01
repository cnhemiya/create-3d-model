# 变更记录 v0.2.0

[← README](../../README.md) ｜ [← SPEC 索引](../../SPEC.md) ｜ [← v0.1.5](changelog-v0.1.5.md)

日期：2027-01-01 ｜ 对应 tag：v0.2.0（取数：`git rev-list -n1 v0.2.0`）

## 中文

### 新增

- **export_mesh.py 二进制 FBX 7.4 导出（`--fbx`）**：单 Mesh 合并，含逐顶点
  法线、逐多边形顶点 UV、按多边形材质索引，并写 Material/Texture/Video 节点
  与同目录相对路径贴图引用；Z-up 坐标（glTF Y-up 写为 (x,−z,y)）、UV 写
  `1 - v`（实测 Blender 5.0 的 FBX 导入器不翻 v）、恒等旋转。记录格式按
  Blender 5.0 自身导出样本逆向实现：`[endOffset u32 绝对][numProps u32]
  [propListLen u32][nameLen u8][name][属性/子记录]`，子记录顺序排布、带子
  记录的节点以空 sentinel（13 字节）收尾、文件尾带 trailer——漏任一项导入报
  「nested block sentinel」。旧版 ASCII 7.4 移至 `--fbx-ascii`（AC-04）。
- **make_3d_model.py `add_box` 每面独立 4 顶点**（每盒 24 顶点），消除六面
  共享 8 顶点逐面覆写 uv 的互串（AC-03）。

### 变更

- **`--fbx` 默认输出格式 ASCII → 二进制**（AC-04）：旧 ASCII 形态保留为
  `--fbx-ascii`（无材质/贴图；实测 Blender 5.0.1 拒收 ASCII FBX）。
- **口径同步**：SKILL.md §2/§3.6/§5/§6（二进制 FBX、sentinel/trailer 坑、
  验收清单改 bpy 复导入）；C-03 验证口径升级；KL-02 改双形态说明；KL-07
  改「仅 ASCII 形态无材质/贴图」；台账 AC-02~04 已接受、TBD-01 收口。

### 修复

- **OBJ `vt` 写 `1 - v` 对齐 OBJ 规范**（uv 原点左下），Blender 导入不再
  上下翻转/图块行错位；`render_gltf.py` OBJ 读回时翻 v 补偿，读回预览与
  glTF 版同向同色（AC-02）。
- **模板 `baseColorTexture` 移入 `pbrMetallicRoughness` 内部**：Blender 导入
  不再回退白色 factor 呈白模；`add_box` uv 互串同修（AC-03）。根因复现与
  修复验证另在外部工作区 kezhan 模型经 bpy 5.0.1 无头完成（2027-01-01）。
- **登记 KL-06**：MTL 无粗糙度/金属度通道，Blender 导入 OBJ 粗糙度默认 0.5
  与 glTF 0.9 不一致，需一致光照表现以 glTF/GLB 为准。

### 验证

- `python3 scripts/doc_guard.py` 与 `--fixtures` 全 0；`black --check` 与
  `python3 -m compileall` 通过
- 模板产物重生成后 `gltf_tool validate` .gltf/.glb 双形态通过；预览正/3/4
  视自检无 uv 互串
- bpy 5.0.1 无头：chibi_girl.glb 节点树 `Image_0 has_data=True`、Base Color
  链接 Principled BSDF；二进制 FBX 导入 OK——UV 多重集与 glTF 导入 100%
  同向、尺寸比 1.0、`AtlasMaterial`/`image0 has_data=True`、EEVEE 渲染贴图
  与朝向正确；OBJ 读回预览与 glTF 预览同向同色
- 外部工作区 kezhan 模型：validate 通过、OBJ 面索引越界 0（2027-01-01）

## English

### Added

- **Binary FBX 7.4 export in export_mesh.py (`--fbx`)**: single merged mesh
  with per-vertex normals, per-polygon-vertex UVs, per-polygon material
  indices, plus Material/Texture/Video nodes referencing the extracted
  texture by same-directory relative path; Z-up coordinates (glTF Y-up
  written as (x,−z,y)), UVs written as `1 - v` (Blender 5.0's FBX importer
  does not flip v), identity rotation. The record format was reverse-engineered
  from Blender 5.0's own export: `[endOffset u32 absolute][numProps u32]
  [propListLen u32][nameLen u8][name][properties/child records]`, children
  laid out sequentially, child-bearing nodes terminated by an empty sentinel
  (13 bytes), and a file trailer — missing any of these makes the importer
  fail with "nested block sentinel". The legacy ASCII 7.4 writer moved to
  `--fbx-ascii` (AC-04).
- **make_3d_model.py `add_box` now uses 4 independent vertices per face**
  (24 per box), removing uv cross-talk from six faces sharing 8 vertices
  (AC-03).

### Changed

- **`--fbx` default output format ASCII → binary** (AC-04): the ASCII form
  remains as `--fbx-ascii` (no materials/textures; Blender 5.0.1 rejects
  ASCII FBX in practice).
- **Documentation alignment**: SKILL.md §2/§3.6/§5/§6 (binary FBX, the
  sentinel/trailer trap, acceptance checklist switched to bpy re-import);
  C-03 verification upgraded; KL-02 re-scoped to the dual formats; KL-07
  re-scoped to "ASCII form only lacks materials/textures"; ledger AC-02~04
  accepted, TBD-01 closed.

### Fixed

- **OBJ `vt` now written as `1 - v`** to match the OBJ spec (uv origin
  bottom-left); Blender no longer imports flipped textures or misaligned
  atlas rows; `render_gltf.py` compensates by flipping v when reading OBJ
  back, so read-back previews match glTF previews in orientation and color
  (AC-02).
- **Template `baseColorTexture` moved inside `pbrMetallicRoughness`**:
  Blender no longer falls back to a white factor (white-model); the
  `add_box` uv cross-talk is fixed in the same change (AC-03). Root-cause
  reproduction and fix verification were additionally completed on the
  kezhan model in an external workspace with headless bpy 5.0.1
  (2027-01-01).
- **KL-06 registered**: MTL carries no roughness/metallic channels, so
  Blender imports OBJ with default roughness 0.5 vs glTF's 0.9; use
  glTF/GLB when identical lighting is required.

### Verified

- `doc_guard.py` and `--fixtures` all green; `black --check` and
  `python3 -m compileall` pass
- Regenerated template artifacts pass `gltf_tool validate` in both .gltf and
  .glb forms; front/3/4 preview self-check shows no uv cross-talk
- Headless bpy 5.0.1: chibi_girl.glb node tree has `Image_0 has_data=True`
  with Base Color linked to the Principled BSDF; the binary FBX imports —
  UV multiset 100% same orientation as the glTF import, dimension ratio 1.0,
  `AtlasMaterial`/`image0 has_data=True`, EEVEE render textured and
  correctly oriented; OBJ read-back preview matches the glTF preview
- External kezhan model: validate passes, OBJ face-index out-of-range count 0
  (2027-01-01)