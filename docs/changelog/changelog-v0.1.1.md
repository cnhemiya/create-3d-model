# 变更记录 v0.1.1

[← README](../../README.md) ｜ [← SPEC 索引](../../SPEC.md) ｜ [← v0.1.0](changelog-v0.1.0.md)

日期：2026-12-27 ｜ 对应 tag：v0.1.1（取数：`git rev-list -n1 v0.1.1`）

## 中文

### 变更

- **脚本更名**：建模模板 `make_girl_model.py` → `make_3d_model.py`（AC-01，
  状态「已登记」；引用全量同步：README×2 / AGENTS / SKILL / 双语手册 /
  code-standards / C-02 契约 / glTF `asset.generator`；旧名仅存于
  changelog-v0.1.0 历史记录）
- **快速开始修复**：README×2 / AGENTS 所载产物落点对齐真实行为——技能内模板
  写 `skills/create-3d-model/models/`（「脚本上上级 models/」约定），照抄不再失败
- **索引登记**：SPEC 分册地图与 AGENTS 文档导航补登 `docs/manual/` 与 `docs/changelog/`
- **changelog-v0.1.0**：头部 tag 指向由 `eb7ec42` 更正为实测 `579a72f`
- **docstring**：建模模板补明产物落点约定

### 验证

- `python3 scripts/doc_guard.py` 与 `--fixtures` 全 0（含版本一致检查）
- 更名后重新生成 `chibi_girl.{gltf,bin,glb}`，`gltf_tool.py validate` 双形态通过
- 旧名残留自查 `grep -rn make_girl_model --include='*.md' --include='*.py' .`：
  仅剩 changelog-v0.1.0 历史记录与 AC-01「变更前」栏

## English

### Changed

- **Script renamed**: modeling template `make_girl_model.py` → `make_3d_model.py`
  (AC-01, status "registered"; all references synced: both READMEs / AGENTS / SKILL /
  both manuals / code-standards / contract C-02 / glTF `asset.generator`; the old name
  survives only in the historical changelog-v0.1.0)
- **Quick start fixed**: artifact locations in both READMEs / AGENTS now match actual
  behavior — the in-skill template writes `skills/create-3d-model/models/`
  ("models/ two levels above the script"), so copy-paste no longer fails
- **Index registration**: SPEC volume map and AGENTS doc nav now list
  `docs/manual/` and `docs/changelog/`
- **changelog-v0.1.0**: header tag pointer corrected from `eb7ec42` to `579a72f`
- **docstring**: the modeling template now states the artifact-location convention

### Verified

- `doc_guard.py` and `--fixtures` all green (including the version-consistency check)
- Artifacts regenerate after the rename and pass `validate` in both .gltf/.glb forms
- Old-name residue check `grep -rn make_girl_model --include='*.md' --include='*.py' .`:
  only the historical changelog-v0.1.0 and the "before change" cell of AC-01 remain
