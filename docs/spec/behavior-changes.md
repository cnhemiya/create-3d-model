# 已接受的对外行为变更（AC）

[← SPEC 索引](../../SPEC.md)

> 登记格式见 spec-helper §4.1（影响接口/变更前/变更后/破坏点，四段缺一不算登记）；
> 状态两段式：已登记 → 已接受（§5.2，置位归人裁决）。

| 编号 | 影响接口 | 变更前 | 变更后 | 破坏点 | 关联 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| AC-01 | `skills/create-3d-model/scripts/make_girl_model.py`（脚本文件名与调用路径） | 生成脚本名为 `make_girl_model.py`，glTF `asset.generator` 字段为 `make_girl_model.py` | 更名 `make_3d_model.py`；README×2 / AGENTS / SKILL / 双语手册 / code-standards / behavior-contracts（C-02）引用同步更新；`asset.generator` 同步更新 | 按旧路径调用者、复制配方指向旧名；自查：`grep -rn make_girl_model --include='*.md' --include='*.py' .`（仅允许 changelog-v0.1.0 历史记录残留） | C-02 | 已接受（2026-12-27，人裁决；复验：doc_guard 全 0＋validate 双形态通过＋旧名残留自查通过） |
