# AGENTS.md

## 项目概述

create-3d-model：纯标准库的程序化 glTF 2.0 建模工具链（生成/校验/渲染预览/OBJ·FBX 导出）
+ 同名技能；Python ≥ 3.10，运行时零依赖（Pillow 仅开发期降采样）。

## 快速开始

生成 `python3 skills/create-3d-model/scripts/make_girl_model.py` ·
校验 `python3 skills/create-3d-model/scripts/gltf_tool.py validate models/chibi_girl.gltf` ·
预览 `python3 skills/create-3d-model/scripts/render_gltf.py models/chibi_girl.glb models/preview.png` ·
导出 `python3 skills/create-3d-model/scripts/export_mesh.py models/chibi_girl.glb --obj models/chibi_girl.obj --fbx models/chibi_girl.fbx`

## 仓库结构

- `skills/create-3d-model/` — 技能：SKILL.md + 工具链五脚本（**权威来源**，C-02）
- `scripts/` — 开发期工具：doc_guard.py（+ 负向夹具）、deploy_skill.py、downsample_image.py（Pillow）
- `docs/spec/` — 规范分册；`docs/references/` — glTF 2.0 规范 PDF + 页码索引
- `assets/` — 参考图；`models/` — 产物（gitignore，可再生）

## 状态指针

当前基线见 SPEC.md「当前基线」；未收口项见 docs/spec/issue-ledger.md；
决策记录见 docs/spec/decision-ledger.md；红线见 docs/spec/security-redlines.md。

## 必跑命令

`python3 scripts/doc_guard.py`（文档自检）·
`python3 scripts/doc_guard.py --fixtures`（负向夹具）·
`python3 skills/create-3d-model/scripts/gltf_tool.py validate models/<name>.gltf`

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
- `docs/references/glTF-2.0-资料索引.md` — 规范页码索引