# 变更记录 v0.1.5

[← README](../../README.md) ｜ [← SPEC 索引](../../SPEC.md) ｜ [← v0.1.4](changelog-v0.1.4.md)

日期：2026-12-30 ｜ 对应 tag：v0.1.5（取数：`git rev-list -n1 v0.1.5`）

## 中文

### 变更

- **新增 docs/spec/git-workflow.md 分册**：落地 spec-helper §9「提交与发版」——
  提交时机（D-06：不自动提交/推送）、diff 三铁律、行尾、commit 拆分、忽略文件、
  版本载体与发版顺序、tag 规则（`v<semver>`、`tag + X.Y.Z` 相对增量语义、冲突
  裁决、附注 tag、撞名检查、只推本次 tag、`^{}` 对账、重命名）、推送（双推、
  只快进、ls-remote 直连）。经双独立审核（事实一致性／规则保真与可执行性）
  修订后落地：补提交时机条、行尾概括改精确、忽略文件陷阱、fresh-clone 证明、
  双推失败处置、首发流程、门禁全量。
- **索引登记**：SPEC.md 分册地图增 git-workflow；AGENTS.md 加全量规则指针；
  双语手册陈旧括注「仓库初始化后生效」替换为分册指针。
- **.gitignore 锚定（D-07）**：无锚定 `models/` 改为显式 `/models/` ＋
  `skills/create-3d-model/models/`；删除 skills/create-3d-model/models/ 现有
  产物（可再生，R-01）；系统技能副本同步清理，与权威副本全目录 diff 同源。

### 验证

- `python3 scripts/doc_guard.py` 与 `--fixtures` 全 0
- `git check-ignore -v`：两处 models/ 均命中显式规则；嵌套 `docs/models_probe/`
  不再被隐式吞掉（锚定生效）
- 系统技能副本与权威副本 `diff -rq` 全目录同源
- 双独立审核均结论「可入库、无阻断项」，两位审核员全部发现已处置

## English

### Changed

- **New docs/spec/git-workflow.md volume**: landed spec-helper §9 "Commit and
  Release" — commit timing (D-06: no auto-commit/push), the three diff iron
  rules, line endings, commit splitting, ignored files, version carrier and
  release order, tag rules (`v<semver>`, relative-increment semantics of
  `tag + X.Y.Z`, conflict adjudication, annotated tags, collision check, push
  only the current tag, `^{}` verification, rename), push (dual push,
  fast-forward only, ls-remote direct). Revised after two independent reviews
  (factual consistency / rule fidelity & executability): added commit-timing
  clause, made the line-ending summary precise, added the ignore-file trap,
  fresh-clone proof, dual-push failure handling, first-release flow, and the
  full gate set.
- **Index registration**: SPEC.md volume map gains git-workflow; AGENTS.md
  gains a pointer to the full rules; the stale parenthetical "(effective once
  the repository is initialized)" in both manuals is replaced with a pointer
  to the volume.
- **.gitignore anchoring (D-07)**: the unanchored `models/` becomes explicit
  `/models/` + `skills/create-3d-model/models/`; existing artifacts under
  skills/create-3d-model/models/ deleted (regenerable, R-01); the system
  skill copy cleaned in sync — full-tree diff same-source with the
  authoritative copy.

### Verified

- `doc_guard.py` and `--fixtures` all green
- `git check-ignore -v`: both models/ locations hit the explicit rules; a
  nested `docs/models_probe/` is no longer silently swallowed (anchoring in
  effect)
- System skill copy vs authoritative copy: full-tree `diff -rq` same-source
- Two independent reviews: both concluded "commit-ready, no blockers"; all
  findings from both reviewers addressed