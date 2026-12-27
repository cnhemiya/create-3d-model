# 变更记录 v0.1.2

[← README](../../README.md) ｜ [← SPEC 索引](../../SPEC.md) ｜ [← v0.1.1](changelog-v0.1.1.md)

日期：2026-12-27 ｜ 对应 tag：v0.1.2（取数：`git rev-list -n1 v0.1.2`）

## 中文

### 变更

- **参考文档更名**：glTF-2.0-资料索引.md → glTF-2.0-index.md（ASCII 名，
  跨平台与 CLI 环境友好）。引用全量同步：SKILL / AGENTS / README×2 /
  双语手册 / changelog-v0.1.0 路径指针；文件自身中文标题保留（内容非文件名）。
  内部文档路径变更，非脚本对外接口，无 AC 登记。

### 验证

- `python3 scripts/doc_guard.py` 与 `--fixtures` 全 0
- 旧名自查 `grep -rn 资料索引 --include='*.md' --include='*.py' .`：
  仅剩文件自身中文标题
- 系统技能副本 `~/.dsh/skills/create-3d-model` 重同步，SKILL.md 经 cmp 同源（C-02）

## English

### Changed

- **Reference doc renamed**: glTF-2.0-资料索引.md → glTF-2.0-index.md (ASCII name,
  friendly to cross-platform and CLI environments). All references synced:
  SKILL / AGENTS / both READMEs / both manuals / changelog-v0.1.0 path pointer;
  the file's own Chinese title is kept (content, not filename). Internal doc path
  change, not a script-facing interface — no AC entry needed.

### Verified

- `doc_guard.py` and `--fixtures` all green
- Old-name residue check `grep -rn 资料索引 --include='*.md' --include='*.py' .`:
  only the file's own Chinese title remains
- System skill copy `~/.dsh/skills/create-3d-model` re-synced; SKILL.md verified
  same-source via cmp (C-02)