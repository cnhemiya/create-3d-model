# 变更记录 v0.1.4

[← README](../../README.md) ｜ [← SPEC 索引](../../SPEC.md) ｜ [← v0.1.3](changelog-v0.1.3.md)

日期：2026-12-30 ｜ 对应 tag：v0.1.4（取数：`git rev-list -n1 v0.1.4`）

## 中文

### 变更

- **提交/推送工作流约定**：不自动提交、不自动推送——改动完成后留在工作区，
  等用户明确指示再 commit/push/tag；用户指示提交时仍按仓库惯例（内容 commit
  与 release commit 分离，release 附 changelog 与附注 tag，双推 origin＋gitee）。
  登记于 AGENTS.md「提交与推送（工作流约定）」节与 decision-ledger D-06
  （用户裁决，2026-12-30）。
- **README×2 变更记录指针修正**：原指向最旧的 changelog-v0.1.0.md（v0.1.0
  时期遗留，易误读为"只有这一版"），改为指向 `docs/changelog/` 目录（一版
  一文件，免每版更新）。
- 文档版本（AGENTS.md ＋ decision-ledger ＋ README×2 指针），无脚本对外
  接口变更，无 AC 登记。

### 验证

- `python3 scripts/doc_guard.py` 与 `--fixtures` 全 0
- v0.1.3 两处修复（BIN chunk 常量字节序、baseColorTexture 嵌套兼容）经外部
  产物交叉验证：客栈房子.glb（three.js r147 导出）在修复后校验器下通过，
  BIN chunk 字节实测 `BIN\0`；客栈房子.obj 面索引越界 0，MTL 6 处 `map_Kd`
  引用与 5 张提取贴图齐全

## English

### Changed

- **Commit/push workflow agreement**: no auto-commit, no auto-push — changes stay
  in the working tree; commit/push/tag only on explicit user instruction. When
  instructed, still follow repo convention (content and release commits separated,
  changelog + annotated tag on release, dual-push origin+gitee). Recorded in the
  AGENTS.md "Commit and Push" section and decision-ledger D-06 (user ruling,
  2026-12-30).
- **README×2 changelog pointer fixed**: previously pointed to the oldest
  changelog-v0.1.0.md (residue from the v0.1.0 era, misleading as if it were
  the only one); now points to the `docs/changelog/` directory (one file per
  version, no per-release update needed).
- Docs-only version (AGENTS.md + decision-ledger + README×2 pointers); no
  script-facing interface change — no AC entry needed.

### Verified

- `doc_guard.py` and `--fixtures` all green
- v0.1.3's two fixes cross-validated against external artifacts: 客栈房子.glb
  (three.js r147 export) passes the fixed validator, BIN chunk bytes measured
  `BIN\0`; 客栈房子.obj has 0 out-of-range face indices, 6 MTL `map_Kd`
  references and 5 extracted textures intact