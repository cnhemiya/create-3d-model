# 变更记录 v0.1.0

[← README](../../README.md) ｜ [← SPEC 索引](../../SPEC.md)

日期：2026-12-26 ｜ 对应提交：`eb7ec42`（初始导入；发版 tag v0.1.0 待打）

## 中文

### 新增

- **建模工具链**（纯 Python 标准库，运行时零依赖）：
  - `make_girl_model.py`：部件表驱动的程序化建模模板（带 UV 与 1024 贴图图集）
  - `gltf_tool.py`：glTF 读写 CLI（`inspect` / `validate` / `convert` / `create` / `dump`）
  - `render_gltf.py`：软件光栅化预览渲染器（采样内嵌贴图；支持 .gltf/.glb/.obj 输入）
  - `export_mesh.py`：导出 OBJ(+MTL+贴图提取) 与 ASCII FBX 7.4
  - `png_util.py`：PNG 编码与带 filter 0-4 反滤波的解码
- **技能**：`skills/create-3d-model/`（SKILL.md 工作流 + 五脚本，自包含复制即部署）
- **规范体系**：`SPEC.md` 索引 + 七个分册（契约 C / 红线 R / 限制 KL / 台账 OPEN·TBD /
  决策 D / 代码标准），编号体系与状态词表统一
- **门禁**：`scripts/doc_guard.py` 文档自检（死链 / 悬空编号 / 状态词 / 版本一致等）
  + `scripts/doc_guard_fixtures/` 5 个负向夹具自证有牙
- **部署与开发工具**：`scripts/deploy_skill.py`（通用部署，退出码 0/1/2）；
  `scripts/downsample_image.py`（LANCZOS 降采样，Pillow 仅开发期）
- **文档**：`AGENTS.md`；双语 `README.md` / `README.en.md`；双语操作手册
  `docs/manual/manual.zh_CN.md` / `manual.en.md`；glTF 2.0 规范页码索引
  `docs/references/glTF-2.0-资料索引.md` + 规范 PDF
- **素材与治理**：`assets/` 参考图与 480 宽预览；`VERSION` 0.1.0；
  `LICENSE` MulanPSL-2.0；`.gitignore`（models/ 可再生、缓存、临时目录）

### 验证

- `python3 scripts/doc_guard.py` 与 `--fixtures` 全 0
- `make_girl_model` 产物 .gltf 与 .glb 双形态 `validate` 通过；渲染/导出冒烟通过
- `deploy_skill` 退出码 0/1/2 三路径实测；远端推送经 `git ls-remote` 核验

### 已知限制

- 见 `docs/spec/known-limitations.md`（KL-01~05：平直着色预览、仅 ASCII FBX、
  models/ 不入库、Pillow 开发期、门禁未接 CI）

## English

### Added

- **Modeling toolchain** (pure Python stdlib, zero runtime dependencies):
  `make_girl_model.py` (parts-table procedural modeling template with UV + 1024 atlas),
  `gltf_tool.py` (glTF CLI: inspect / validate / convert / create / dump),
  `render_gltf.py` (software rasterizer sampling embedded textures; .gltf/.glb/.obj input),
  `export_mesh.py` (OBJ+MTL with texture extraction, ASCII FBX 7.4),
  `png_util.py` (PNG encode/decode with filter 0-4 unfiltering)
- **Skill**: `skills/create-3d-model/` (SKILL.md workflow + five scripts, self-contained)
- **Spec system**: `SPEC.md` index + seven volumes (C / R / KL / OPEN·TBD / D / standards)
- **Gates**: `scripts/doc_guard.py` documentation gate + 5 negative fixtures under
  `scripts/doc_guard_fixtures/`
- **Deploy & dev tools**: `scripts/deploy_skill.py` (exit codes 0/1/2);
  `scripts/downsample_image.py` (LANCZOS, Pillow dev-time only)
- **Docs**: `AGENTS.md`; bilingual READMEs; bilingual manuals; glTF 2.0 page index + spec PDF
- **Assets & governance**: `assets/` reference image + 480-wide preview; `VERSION` 0.1.0;
  `LICENSE` MulanPSL-2.0; `.gitignore` (regenerable models/, caches, temp dirs)

### Verified

- `doc_guard.py` and `--fixtures` all green; model artifacts pass `validate` in both forms;
  render/export smoke tests pass; deploy exit paths tested; remote push verified via
  `git ls-remote`

### Known limitations

- See `docs/spec/known-limitations.md` (KL-01~05)