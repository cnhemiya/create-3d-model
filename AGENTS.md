# AGENTS.md

## 项目概述

create-3d-model：纯标准库的程序化 glTF 2.0 建模工具链（生成/校验/渲染预览/OBJ·FBX 导出）
+ 同名技能；Python ≥ 3.10，运行时零依赖（Pillow 仅开发期降采样）。

## 快速开始

生成 `python3 skills/create-3d-model/scripts/make_3d_model.py`（产物写技能目录
`skills/create-3d-model/models/`，即「脚本上上级 models/」）·
校验 `python3 skills/create-3d-model/scripts/gltf_tool.py validate skills/create-3d-model/models/chibi_girl.gltf` ·
预览 `python3 skills/create-3d-model/scripts/render_gltf.py skills/create-3d-model/models/chibi_girl.glb skills/create-3d-model/models/preview.png` ·
导出 `python3 skills/create-3d-model/scripts/export_mesh.py skills/create-3d-model/models/chibi_girl.glb --obj skills/create-3d-model/models/chibi_girl.obj --fbx skills/create-3d-model/models/chibi_girl.fbx`

## 仓库结构

- `skills/create-3d-model/` — 技能：SKILL.md + 工具链五脚本（**权威来源**，C-02）
- `scripts/` — 开发期工具：doc_guard.py（+ 负向夹具）、deploy_skill.py、downsample_image.py（Pillow）
- `docs/spec/` — 规范分册；`docs/references/` — glTF 2.0 规范 PDF + 页码索引
- `assets/` — 参考图；`models/` — 工作区 make_<name> 脚本的产物（gitignore，可再生；
  技能模板产物在技能目录 `models/`）

## 状态指针

当前基线见 SPEC.md「当前基线」；未收口项见 docs/spec/issue-ledger.md；
决策记录见 docs/spec/decision-ledger.md；红线见 docs/spec/security-redlines.md。

## 必跑命令

`python3 scripts/doc_guard.py`（文档自检）·
`python3 scripts/doc_guard.py --fixtures`（负向夹具）·
`python3 skills/create-3d-model/scripts/gltf_tool.py validate models/<name>.gltf`
（models/ 按脚本位置解析：工作区脚本→工作区 models/，技能模板→技能目录 models/）

## 提交与推送（工作流约定）

- **不自动提交、不自动推送**：改动完成后留在工作区，等用户明确指示再
  commit/push/tag（2026-12-30 用户裁决，D-06；v0.1.3 及之前的自动提交保留）。
- 用户指示提交时仍按仓库惯例：内容 commit 与 release commit 分离，
  release 附 changelog 与附注 tag，双推 origin＋gitee。
- 提交/tag/发版/推送全量规则见 `docs/spec/git-workflow.md`（spec-helper §9 落地）。

## Never 规则（防错清单摘要）

- 手改 `models/` 产物：参数只改脚本，产物重生成（R-01）
- 工具链脚本改一边不改另一边：技能目录为权威，副本须 cmp 同源（C-02）
- 把 sRGB 十六进制直接写进 baseColorFactor（R-03）
- /tmp 放测试产物（每次 bash 调用间被清理）；uv 缓存只读需 UV_CACHE_DIR
- 退出码 0 当成功：关键命令后验证副作用（git diff --cached、文件存在）

## 文档导航

- `SPEC.md` — 规范索引（编号体系/基线/维护规约）
- `docs/spec/code-standards.md` — 写脚本前必读
- `skills/create-3d-model/SKILL.md` — 建模工作流
- `docs/references/glTF-2.0-index.md` — 规范页码索引
- `docs/manual/manual.zh_CN.md` / `manual.en.md` — 操作手册（部署/命令/排错）
- `docs/changelog/` — 变更记录（一版一文件）
