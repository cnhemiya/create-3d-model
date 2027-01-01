---
name: create-3d-model
description: >-
  程序化 glTF 2.0 建模流程：把参考图/截图拆解为部件表，用纯标准库 Python 脚本生成
  .gltf/.glb（可加 UV 与贴图图集），用软件光栅化渲染预览做视觉校验与比例迭代，
  结构校验后导出 OBJ/FBX。当用户说「建/做/画一个 3D 模型」「按这张参考图/截图建模」
  「做个低模或风格化模型」「加 UV 或贴图」「改模型比例/颜色/细节」「导出 OBJ/FBX」
  「渲染模型预览图」「校验 gltf」，或在本工作区提到 gltf/glb/低模/建模/贴图 时使用；
  即使用户只给一张图说"做成模型"也应触发。
---

# create-3d-model：程序化 glTF 建模工作流

## 1. 理念

模型不靠手算坐标，而是**代码生成**：一张部件表（名称 + 颜色 + 几何种类与参数）
驱动全部几何；视觉正确性靠**渲染预览迭代**（出图 → 看 → 改参数 → 重生成），
结构正确性靠 `gltf_tool validate` 机器校验。这样比例、配色、细节都可以低成本重跑。

适用：风格化/低模/Q 版角色、道具、场景摆件等"几何体块组合"类模型；
不适合需要雕刻曲面细节或照片级资产的场合（那类建议先找 DCC 工具建模再导入）。

## 2. 工具链与目录

技能自带五个脚本（本技能目录 `scripts/`，权威来源）；工作区 `scripts/` 只放开发期
工具、不重复工具链。下文命令中 `SK` 指技能脚本目录：

| 脚本 | 职责 |
|---|---|
| `gltf_tool.py` | glTF 读写 CLI：`inspect`（概要/包围盒）、`validate`（结构校验）、`convert`（.gltf↔.glb）、`create`（示例立方体）、`dump` |
| `render_gltf.py` | 纯标准库软件光栅化预览器；`--az --el --dist --target-y --fov` 调相机；会解码并采样内嵌贴图，预览即贴图效果 |
| `export_mesh.py` | 导出 OBJ(+MTL+贴图提取) 与二进制 FBX 7.4（`--fbx-ascii` 旧版 ASCII 变体） |
| `png_util.py` | PNG 编码 / 带 filter 0-4 反滤波的解码 |
| `make_3d_model.py` | **完整建模模板**（带 UV+贴图的女仆女孩）：部件表 `_PART_SPECS`、带 uv 构造器、`build_atlas` 图集；写新模型脚本时复制它改 |

工作区 `scripts/` 只放开发期工具（不随技能分发）：`doc_guard.py`（+ 负向夹具）、
`deploy_skill.py`（通用部署）、`downsample_image.py`（图像降采样）；
构造器库、打包器与颜色转换统一以技能自带的 `make_3d_model.py` 为准。

规范资料：`docs/references/glTF-2.0.pdf` + `docs/references/glTF-2.0-index.md`
（按页码查属性语义，如 §3.4 坐标系 p.25、§5 属性参考 p.76、GLB 结构 p.73）。

产物目录：工作区 `models/`（.gltf/.bin/.glb、图集、预览图）。

## 3. 完整流程

### 3.1 读参考图并拆部件表

1. 用 read_image 看原图，**以图像内容为准**（扩展名可能骗人：曾遇 `.png` 内实为
   webp、与历史会话拿到的图不一致）。
2. 把画面拆成部件清单：每个部件 = 名称 + 颜色（十六进制）+ 几何种类与参数。
   风格化角色常用种类：椭球（体块/头发/五官底）、锥（尖发/鳍饰）、圆柱/截锥
   （躯干/裙/四肢）、环面（领口/荷叶边/头饰带）、盒（蝴蝶结/鞋/面板）、
   球珠环（蕾丝 scallop）。
3. 按**层序**排部件（自底向上绘制顺序无关，但排布思维按层）：
   后发 → 脸 → 刘海/鬓发 → 头饰/发饰 → 躯干 → 领口/胸前件 → 裙/围裙 →
   手臂/手 → 腿/鞋。先做大体块再做附件，避免附件被后续大体会盖住。
4. Q 版比例参考：头径约占全高 1/3~1/2；眼睛大且靠脸下半；四肢短圆柱。

### 3.2 写建模脚本

新建 `scripts/make_<name>_model.py`（复制技能 `make_3d_model.py` 改最快）：

- 部件表驱动：`_PART_SPECS = [(名称, 图块/颜色, 构造键), ...]`；
  `_build_part(kind, pos, idx, uv)` 用 if/elif 分发到构造器。
- 构造器约定：**pos / idx / uv 三个列表同步追加**（每个顶点对应一个 uv）；
  索引存全局顶点下标，打包时由 `build_gltf` 重映射为各 primitive 的局部下标。
- 常用构造器签名（带 uv 版，见 make_3d_model.py）：
  - `_ring(pos, uv, radius, y, seg, v)` 环形顶点
  - `add_ellipsoid(pos, idx, uv, center, radii, seg_lon, seg_lat)` 球面 uv 展开
  - `add_torus(pos, idx, uv, center, major, minor, seg_major, seg_minor)`
  - `add_frustum(pos, idx, uv, r0, y0, r1, y1, seg)` v 按高度线性（v=0 在底边）
  - `add_box(pos, idx, uv, center, size, rot_x_deg=0)` 绕 X 旋转贴斜面
  - `_offset_cone / _offset_cyl(pos, idx, uv, cx, cz, ...)` 带水平偏移的锥/柱
- 颜色：十六进制 sRGB；`baseColorFactor` 要线性值（c≤0.04045 取 c/12.92，
  否则 ((c+0.055)/1.055)^2.4）。
- 纯几何低模**不写 NORMAL**（查看器默认平直着色，正好是风格化需要的 facet 感）；
  材质设 `doubleSided: true`，避免绕序失误导致背面剔除露馅。

### 3.3 生成与校验

```bash
SK=skills/create-3d-model/scripts
python3 scripts/make_<name>_model.py          # → models/<name>.{gltf,bin,glb}
python3 $SK/gltf_tool.py validate models/<name>.gltf
python3 $SK/gltf_tool.py validate models/<name>.glb
python3 $SK/gltf_tool.py inspect models/<name>.glb   # 核对顶点/三角形/包围盒
```

产物目录约定：make_* 脚本写到"脚本上上级/models/"——工作区版本写工作区 `models/`，
技能内副本会写技能目录下的 `models/`（测试后清理或移入工作区）。

validate 会抓：版本、引用越界、bufferView/accessor 越界、byteStride 对齐、
索引值超顶点数、动画/材质/贴图引用、extensionsUsed 一致性。报错就改部件参数，
不要改校验器。

### 3.4 渲染预览与迭代

```bash
SK=skills/create-3d-model/scripts
python3 $SK/render_gltf.py models/<name>.glb models/preview_<name>.png \
    --az 0 --el 6 --dist 5 --target-y <主体中心高度> --fov 40
```

出图后 read_image 自检：部件是否齐全、有无互相误遮、配色是否接近参考图。
**一次只改一个参数**便于归因。常见视觉问题与修法：

| 症状 | 原因与修法 |
|---|---|
| 脸只露一条横带 | 发冠前表面 z > 脸前表面 → 发冠后移、压扁 rz |
| 眼睛被刘海尖发盖住 | 尖发锥 z 范围大于眼睛前表面 → 尖发外移/上移/减半径 |
| 头饰像厨师帽 | 环面 minor 与压扁椭球过大 → 减 minor、降 ry |
| 围裙/面板悬空浮在体表 | 竖直接触斜面体 → `add_box(rot_x_deg=...)` 贴斜面，或推入体面 0.02~0.03 |
| 脸下半发黑像口罩 | 环境光过低 → 渲染器 `diff = 0.45 + 0.55*max(dot(n,light),0)` |
| 装饰环被荷叶边遮 | 把环的 y 抬到荷叶边顶面之上、半径贴体表 |
| 整体比例失调 | 对照参考图量像素比例（头/身高、眼距），换算成部件参数 |

迭代 2~4 轮直到与参考图一致；每轮重跑 3.3 的 validate。

### 3.5 UV 与贴图（如需）

- 图集：1024×1024、4×4 个 256 图块（`build_atlas` + `TILE_INDEX` 登记图块名→列行）；
  用椭圆/椭圆环/行带等基元画图案（蕾丝 scallop、金边、鲸鱼、脸部腮红嘴眉、发丝高光）。
- 每部件的 0..1 uv 在打包前重映射到所属图块矩形：`uv = ((tx+u)/4, (ty+v)/4)`。
- 贴图以 `images[0].bufferView` 嵌入 buffer（4 字节对齐），材质在
  `pbrMetallicRoughness` 内挂 `baseColorTexture`（层级约定见 §4）；
  render_gltf 会解码采样，预览图即贴图效果。
- 脸部球面 uv：脸正面在 u=0.25、赤道 v=0.5；画五官时按此定位图块坐标。
- 裙摆截锥 v=0 在底边：金边/下摆图案画在图块顶部。

### 3.6 导出（如需）

```bash
SK=skills/create-3d-model/scripts
python3 $SK/export_mesh.py models/<name>.glb \
    --obj models/<name>.obj --fbx models/<name>.fbx
```

- OBJ：逐 primitive 分 `g` 组 + `usemtl`；贴图材质写 `map_Kd` 并把内嵌贴图提取到
  OBJ 同目录（`texture_N.png`）；无贴图材质写线性 `Kd`。OBJ 需与 .mtl、贴图同目录。
- FBX：二进制 7.4 单 Mesh 合并（`--fbx`）；含逐顶点法线（相邻面平均）、
  逐多边形顶点 UV、按多边形材质索引与 Material/Texture/Video 节点（贴图按
  同目录相对路径引用）；Z-up 坐标（glTF Y-up 写为 (x,−z,y)）、UV 写 `1 - v`
  （FBX 导入器不翻 v）、恒等旋转；旧版 ASCII 7.4 走 `--fbx-ascii`（无材质/
  贴图，Blender 5.x 拒收）。多边形末顶点用补码负索引标记。

### 3.7 交付与汇报

交付 `models/` 下产物 + 预览图；汇报包含：部件构成、顶点/三角形计数、
校验结论、预览图（正面与 3/4 侧视）、与参考图的差异说明。

## 4. glTF 关键约定速查

- 右手坐标系、+Y 向上、单位为米（规范 §3.4，p.25）。
- `.gltf` = JSON + 外部 `.bin`/图像；`.glb` = 12 字节头（magic `glTF`、version 2、
  总长度回写 offset 8）+ JSON chunk（空格补齐）+ BIN chunk（`\x00` 补齐），均 4 字节对齐。
- GLB 中 buffer[0] **不带 uri**（隐含 BIN chunk）。
- 访问器 componentType：5120/5121/5122/5123/5125/5126；type：SCALAR/VEC2/VEC3/VEC4/MAT*。
- 索引类型用 UNSIGNED_SHORT（5123）时单 primitive 顶点下标须 < 65536。
- `baseColorFactor`/`Kd` 为线性 RGB；显示色 = sRGB(线性)。
- bufferView `byteStride` 非 0 时须 4 的倍数；accessor `byteOffset` 须对齐分量大小。
- PBR 贴图引用（`baseColorTexture` 等）必须写在 `pbrMetallicRoughness` **内部**；
  放材质顶层会被 Blender 等解析器忽略 → 白模。
- uv 原点：glTF 在左上（v 向下）、OBJ 规范在左下（v 向上）；导出 OBJ 时 `vt`
  须写 `1 - v`，否则 Blender 的 OBJ 导入上下翻转、图集图块行错位。
- 更多语义按 `docs/references/glTF-2.0-index.md` 的页码查 PDF 原文。

## 5. 环境坑（实测）

- `/tmp` 在每次 bash 调用之间被清理：测试产物放工作区临时目录（如 `.verify/`），用完删除。
- uv 缓存只读：用 uv/black 前 `export UV_CACHE_DIR=$(mktemp -d)/uv-cache`。
- black 不在全局：`uv run --with black black -q <files>`；行宽 88。
- `add_sphere(..., seg_lon, seg_lat, squash)` 的 `squash` 无默认值，调用必须传。
- 索引追加用逐个整数 `idx += [a, b, c]`；写成元组列表会让 `struct.pack` 报错。
- 共享顶点数组时索引必须重映射为局部下标，否则 validate 报越界。
- 判定文件格式看内容（GLB 以 `glTF` 魔数开头），不要只信扩展名。
- `render_gltf.py` 无条件逐 primitive 采样贴图，查不出「贴图没挂上」类结构错误；
  怀疑白模时用 bpy（`uv pip install bpy`）无头导入复核节点树。
- `add_box` 六面共享 8 顶点时逐面覆写 uv 会互串（顶面串到图块边界出噪点）；
  带贴图的模型每面应独立 4 顶点（模板 `add_box` 已改为每面独立 4 顶点，
  自写盒构造器时照此办理）。
- Blender 5.0 的 FBX 导入器拒收 ASCII FBX（`ASCII FBX files are not
  supported`）；手写二进制 FBX 时，带子记录的节点须以空 sentinel 记录
  （endOffset=0、nameLen=0，占 13 字节）收尾，文件尾须带 trailer
  （12 零＋GUID＋14 零＋版本号＋120 零＋GUID），漏写任一项报
  「nested block sentinel」类导入错误。

## 6. 验收清单

- [ ] `validate` 对 .gltf 与 .glb 均通过
- [ ] 预览图与参考图部件位置/颜色一致（read_image 自检，迭代到满意）
- [ ] `inspect` 的顶点/三角形/包围盒与预期一致，计数记入交付说明
- [ ] 若导出：OBJ 面索引越界检查为 0；FBX 用 bpy 无头复导入：UV 多重集与
      glTF 导入同向、尺寸一致、贴图链接生效（`--fbx-ascii` 形态查 `Vertices`
      分量数 = 3×顶点数、`PolygonVertexIndex` 个数 = 3×三角形数）
- [ ] 改动脚本通过 black 与 `python3 -m compileall`
- [ ] 引用工具链脚本一律走技能路径（`skills/create-3d-model/scripts/`）；工作区 `scripts/` 只放开发期工具
