# Git 工作流（git-workflow）

[← SPEC 索引](../../SPEC.md)

> 落自 spec-helper §9「提交与发版」（2026-12-30）。本分册是仓库内 commit／tag／
> 发版／推送规则的权威文本；AGENTS.md「提交与推送（工作流约定）」是其摘要。
> 只记录已验证事实；实例出自本仓库历史与对应会话记录。

## diff 三条铁律（跨平台仓库必备）

```bash
git --no-pager diff --no-ext-diff                      # 绕开全局 external diff（meld 等常与自动化不兼容）
git --no-pager diff --no-ext-diff --ignore-cr-at-eol   # 行尾未收敛时才能看清真实改动
git ls-files --eol                                     # 区分 index 侧与工作区侧的行尾
```

## 行尾

- 现状（2026-12-30 经 `git ls-files --eol` 验证）：无 `.gitattributes`；
  36 个文本文件 index/工作区均 LF；`VERSION` 单行无行尾符（`i/none w/none`）；
  3 个二进制（2 张 PNG、`docs/references/glTF-2.0.pdf`）为 `-text`。
- 若引入 `.gitattributes`：`* text=auto eol=lf`；脚本/配置显式 `eol=lf`；
  二进制显式 `binary`。行尾规范化须单独成 commit 且做到「纯行尾」，
  前提 `.gitattributes` 已在前置「仓库配置」commit 单独提交。

## 提交时机

- 不自动提交、不自动推送：改动完成后留在工作区，等用户明确指示再
  commit/push/tag（2026-12-30 用户裁决，D-06；v0.1.3 及之前的自动提交保留）。
- 用户指示提交时按「commit 拆分」与「发版顺序」执行；tag 冲突走「tag 规则」
  的裁决流程。

## commit 拆分

- 分组顺序：仓库配置 → 依赖与构建 → 代码（+测试）→ 文档 → 发版。
- 内容 commit 与发版 commit 分离；发版 commit 携带版本 bump 与 changelog。
- message 写为什么＋怎么验（贴可复现命令），如实标注未验证部分。
- 本仓库无单元测试套件；doc_guard 夹具与 gltf_tool validate 是事实上的回归
  门禁，代码改动后跑相关冒烟（code-standards「改动后必跑」）。

## 忽略文件

- 无锚定陷阱：模板式 `.gitignore` 的 `lib/`、`var/`、`models/` 类规则匹配任意
  深度、会静默吞掉真实源码目录；加规则后先 `git check-ignore -v` 验证。
- 本仓库现状：`.gitignore` 对 models/ 采用两条**锚定**规则（`/models/` ＋
  `skills/create-3d-model/models/`）——工作区与技能目录两处均为可再生产物
  （D-02/R-01），技能模板产物经裁决不入库（D-07，2026-12-30，现有产物已删）；
  `__pycache__/`、`.verify/` 保持无锚定（任意深度即其本意）。
  副作用：全新 clone 缺技能模板产物，快速开始的 validate 一步须先跑
  make_3d_model.py 生成（快速开始顺序本为先生成→后校验，不构成断裂）。
- 补缺而不重写（先读现状）；有意不加的规则写注释说明理由。

## 版本载体与发版顺序

- 版本载体：根级 `VERSION` 文件，单行 semver、不带前后缀（D-05）；
  SPEC.md「当前基线」行引用它并附取数命令
  `git describe --tags 2>/dev/null || git rev-parse --short HEAD`。
  同一事实只在一处——其他文档引用，不各写一份。
- 0.x 阶段：patch 只放 bugfix，不兼容变更走 minor（判据是「使用方升级后
  是否会静默改变行为」，不是改了几个文件）。
- 首发（仓库尚无 tag）：以 VERSION 文件内容为版本基线，其余流程相同。
- 发版顺序：bump VERSION 与更新 SPEC.md 基线行**同一 commit**（拆开会留
  门禁红的中间态）→ 跑门禁全绿（AGENTS.md「必跑命令」全量：doc_guard 与
  --fixtures、gltf_tool validate；脚本改动另按 code-standards 跑 black/
  compileall 与冒烟）→ 打 tag → 发版 commit 上 `git describe --tags
  --exact-match` 验证一致。
- changelog：一版一文件 docs/changelog/changelog-v<semver>.md，发版（打 tag）
  时新建、随发版 commit 一起提交；按 Keep a Changelog 六类分组（新增/变更/
  修复/废弃/移除/安全），可附「验证」节（本仓库惯例）；首行放回 SPEC 索引与
  上/下版链接；只写已验证事实。

## tag 规则

- 命名沿用仓库既有 `v<semver>` 约定，不引入第二种命名式；版本线保持连续，
  不无故从更低序号另起新线（反例：已有 v0.1.0–v0.1.3 时误打 v0.0.1）。
- `tag + X.Y.Z` 是**相对增量**指令，不是绝对版本号：以上一版 tag（本地＋
  远端核对取最新）为基线；delta 中非零的位决定增量级别——该位 +1、低于它
  的位归 0、高于它的位不变。本仓库实例：上一版 v0.1.3，`tag + 0.0.1` →
  v0.1.4（2026-12-30 实际发版）；同理 `tag + 0.1.0` → v0.2.0、`tag + 1.0.0` → v1.0.0。
- 用户给的**绝对**版本号与现有版本线冲突（低于最新 tag，或级别含糊）时：
  不照打也不静默改号——先核对本地＋远端 tag，报告冲突并等用户裁决后再动手；
  报告时给出续线候选作推荐项。版本级别（patch/minor/major）同样由用户裁决。
  commit 与 tag 解耦：commit 不受冲突影响可先做，tag 环节单独等裁决。
  实例（会话记录，2026-12-30）：「tag + 0.0.1」先询问裁决（确认为相对增量
  → v0.1.4）再打；§9 原型实例为异库「先打后裁返工」——教训：不问先打会返工。
- 优先附注 tag（`-a -m`／`-a -F`）；轻量 tag 不带日期与说明，日后无从追溯。
- 打 tag 前先 `git tag -l` ＋ `git ls-remote --tags` 查撞名（撞名往往暴露
  「版本声明与历史 tag 早已不一致」的陈年矛盾）。
- 只推本次要发的 tag，不顺手把历史 tag 全推上去（那是发布决策，交还用户）。
- 推送后直连远端核验：`git ls-remote <remote> refs/tags/<tag>^{}` 应等于
  `git rev-parse <tag>^{commit}`，且等于目标提交。
- 打错 tag 重命名：先建新 tag 再删旧 tag（本地 `git tag -d <旧>`，远端
  `git push <remote> :refs/tags/<旧>`）；两 tag 指向同一提交时无内容丢失。

## 推送

- 本仓库远程：origin（github）＋ gitee；用户指示推送时**双推**两个远程
  （仓库惯例，见 AGENTS.md 与发版历史，如 40152d6「默认双推」验证提交）。
- 双推顺序：先 origin 后 gitee；一成一败时报告用户、不静默强推重试；
  远端不可达同理。
- 提交完整性：全新 clone 到临时目录跑全套门禁证明——漏提交必需文件会当场
  失败（D-06 人裁提交模式下「漏 git add」风险真实存在）。
- 只快进，不用裸 `--force`；确需重写未发布分支时仅 `--force-with-lease`
  且经人裁决。
- 验证一律用 `git ls-remote` 直连远端取 SHA，不读本地 `remotes/*` 缓存
  （push 失败或被人推过时它会说谎）。
