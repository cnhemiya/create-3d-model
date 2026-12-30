# create-3d-model 操作手册（zh_CN）

[← README](../../README.md) ｜ [← SPEC 索引](../../SPEC.md)

适用版本：0.1.5（取数：`cat VERSION`）。本手册覆盖部署、命令、编辑配方、预览迭代、导出互操作与排错表；规范事实以 `docs/spec/` 分册为准，工作流以 `skills/create-3d-model/SKILL.md` 为准。

## 1. 部署

### 1.1 复制部署（示例 DSH）

```bash
cp -a skills/create-3d-model ~/.dsh/skills/
```

代理经技能目录自动发现（读 SKILL.md frontmatter）；其他宿主放入其技能目录即可。

### 1.2 通用部署脚本

```bash
python3 scripts/deploy_skill.py            # 自动部署到本机已存在的候选目录
python3 scripts/deploy_skill.py <目标目录>  # 指定其他宿主技能目录
```

行为：先删旧副本再整目录复制（幂等）；部署后校验目标 SKILL.md 并打印落点。
退出码：0 成功；1 候选存在但部署失败（如只读/权限）；2 候选都不存在（提示指定路径）。

> 副本是快照而非源：技能改动后重跑同步（C-02 单一来源契约）。

## 2. 命令参考

所有命令在工作区根执行；`SK = skills/create-3d-model/scripts`。

### 2.1 建模与校验（gltf_tool.py）

```bash
python3 $SK/gltf_tool.py inspect  models/chibi_girl.glb   # 概要：对象统计/包围盒/材质
python3 $SK/gltf_tool.py validate models/chibi_girl.gltf  # 结构校验（.glb 同）
python3 $SK/gltf_tool.py convert  a.gltf b.glb            # 互转（按扩展名判方向）
python3 $SK/gltf_tool.py create   out/cube                # 生成示例立方体三件套
python3 $SK/gltf_tool.py dump     models/chibi_girl.gltf  # 美化打印 JSON
```

退出码 0 通过 / 1 校验或读写错误 / 2 参数错误。

### 2.2 预览渲染（render_gltf.py）

```bash
python3 $SK/render_gltf.py models/chibi_girl.glb out.png \
  --az 0 --el 6 --dist 5 --target-y 1.1 --fov 40 --size 720
```

- 输入支持 `.gltf` / `.glb` / `.obj`（OBJ 走 MTL 的 Kd 与 map_Kd 贴图）
- `--az/--el` 方位角/仰角（度），`--dist` 相机距离，`--target-y` 注视点高度，`--size` 画布边长
- 内嵌贴图会被解码采样；预览为平直着色（KL-01），非成品视觉

### 2.3 导出（export_mesh.py）

```bash
python3 $SK/export_mesh.py models/chibi_girl.glb \
  --obj models/chibi_girl.obj --fbx models/chibi_girl.fbx
```

OBJ 附带同目录 `.mtl` 与 `texture_0.png`（内嵌贴图提取）；FBX 为 ASCII 7.4 单 Mesh（KL-02）。

### 2.4 其他工具

```bash
python3 skills/create-3d-model/scripts/make_3d_model.py   # 生成模型与图集
python3 scripts/downsample_image.py assets/x.png 480 [--out y.png]  # 降采样（Pillow）
python3 scripts/doc_guard.py [--fixtures]                   # 文档门禁/负向夹具
```

## 3. 编辑配方

### 3.1 改部件颜色

贴图版颜色由图集图块决定：改 `TILE_BASE` 底色或在 `build_atlas()` 里加图案；
部件换图块改 `_PART_SPECS` 第二列。非贴图材质才用线性 `baseColorFactor`（R-03）。

### 3.2 加/改部件

1. `_PART_SPECS` 增加 `(名称, 图块, 构造键)`；
2. `_build_part()` 加分支，调用构造器；
3. 构造器保持 **pos / idx / uv 三列表同步追加**；索引存全局下标，打包时自动重映射（R-02）。

### 3.3 改比例

只动 `_build_part()` 里的 center / radii / size / seg 参数；一次改一个变量便于归因。

### 3.4 新模型

```bash
cp skills/create-3d-model/scripts/make_3d_model.py scripts/make_<name>_model.py
```

重写 `_PART_SPECS` 与 `_build_part()`；注意产物写"脚本上上级/models/"。

### 3.5 改图集

`build_atlas()` 内以椭圆/椭圆环/行带基元绘制；图块坐标对照 `TILE_INDEX`；
脸正面 = u 0.25、赤道 v 0.5；裙摆 v=0 在底边（图块顶部）。

## 4. 预览迭代工作流

生成 → validate → 渲染 → read_image 自检 → 改一个参数 → 重跑。
常见症状→修法速查：

| 症状 | 修法 |
| --- | --- |
| 脸只露一条横带 | 发冠后移、压扁 rz |
| 眼睛被刘海盖 | 尖发外移/上移/减半径 |
| 头饰像厨师帽 | 减环面 minor、降椭球 ry |
| 配件悬空 | `add_box(rot_x_deg=…)` 贴斜面 |
| 下半脸发黑 | 渲染器环境光 0.45 |
| 装饰被荷叶边遮 | 环 y 抬到荷叶边顶面之上 |

## 5. 导出与互操作

- OBJ 必须与 `.mtl`、`texture_0.png` 同目录移动/复制
- FBX 仅 ASCII 7.4；需二进制时用 Blender 转存（TBD-01 待实导入取证）
- 导出后自检：OBJ 面索引越界为 0；FBX `Vertices` 分量 = 3×顶点数

## 6. 排错表

| 症状 | 原因 | 处置 |
| --- | --- | --- |
| validate 报索引越界 | 共享顶点未重映射 | 确认走 `build_gltf` 重映射（R-02） |
| `struct.error: not an integer` | idx 混入元组 | 逐整数追加 `idx += [a, b, c]` |
| `add_sphere` 缺参数 | squash 无默认值 | 显式传 squash |
| 找不到 models/ 产物 | make_* 写脚本上上级 models/ | 核对调用路径或移动产物 |
| OBJ 渲染无贴图 | texture_0.png 不同目录 | 与 OBJ 同目录放置 |
| uv/black 报只读缓存 | uv 缓存目录只读 | `export UV_CACHE_DIR=$(mktemp -d)/uv-cache` |
| 测试产物消失 | /tmp 每次调用间清理 | 产物放工作区并清理 |
| deploy 退出 1 | 候选目录只读/权限 | 查权限或指定目标 |
| deploy 退出 2 | 候选目录都不存在 | 指定目标技能目录 |
| 文档门禁报悬空编号 | 编号未在任何分册定义 | 在定义分册补行或改引用 |

## 7. 门禁与发版

```bash
python3 scripts/doc_guard.py && python3 scripts/doc_guard.py --fixtures
uv run --with black black -q <改动脚本>
python3 -m compileall -q scripts skills/create-3d-model/scripts
```

版本写于 `VERSION`；发版时同步 SPEC.md「当前基线」与 git tag；全量规则见 `docs/spec/git-workflow.md`。

## 8. 相关文档

- 工作流与触发条件：`skills/create-3d-model/SKILL.md`
- 规范索引/契约/红线/限制/台账：`SPEC.md` 与 `docs/spec/`
- glTF 2.0 规范页码索引：`docs/references/glTF-2.0-index.md`
- 英文手册：`docs/manual/manual.en.md`