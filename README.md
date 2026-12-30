# create-3d-model

语言：中文 | [English](README.en.md)

[![Version](https://img.shields.io/badge/version-0.1.3-blue)](VERSION)
[![License](https://img.shields.io/badge/license-MulanPSL--2.0-green)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

> 让 AI 直接造 glTF 2.0 模型：参考图拆解为部件表程序化生成、结构校验、软件渲染预览、UV 贴图图集与 OBJ/FBX 导出，全部纯 Python 标准库。

create-3d-model 是一个通用 AI skill（Agent Skills 格式）及其配套工具链：让 AI 把参考图/截图拆解为部件表（名称 + 颜色 + 几何），程序化生成 .gltf/.glb（含 UV 与贴图图集），用纯标准库软件光栅化渲染预览做视觉校验，并导出 OBJ/FBX。技能目录自包含（SKILL.md + 五个脚本），纯标准库实现、无 pip 依赖（Pillow 仅开发期降采样），复制到任何有 Python 3.10+ 的机器即可使用。

![Q 版女仆女孩模型正面预览（程序化生成，含贴图）](assets/dsh-girl-preview.png)
![参考图（网络图片，角色形象归属原图出处）](assets/dsh-girl.png)

说明：dsh-girl 是参考网络上的图片画的模型——角色形象归属原图出处，本仓库只含建模与渲染的工具链产物。

## ✨ 特性

- **五脚本工具链**：`make_3d_model.py` 部件表驱动生成 / `gltf_tool.py` 读写与校验（`inspect` / `validate` / `convert` / `create` / `dump`）/ `render_gltf.py` 软件渲染预览（采样内嵌贴图）/ `export_mesh.py` 导出 OBJ+MTL 与 ASCII FBX / `png_util.py` PNG 编解码
- **UV + 贴图图集**：1024 图集 4×4 图块按 UV 区域区分（蕾丝 / 裙摆金边 / 围裙鲸鱼 / 脸部 / 发丝高光），嵌入 GLB buffer，单 Atlas 材质
- **自包含零依赖**：技能目录自带全部脚本；无 pip、无 venv，复制即部署
- **门禁保护**：`doc_guard.py` 文档门禁（死链 / 悬空编号 / 状态词 / 版本一致）+ 5 个负向夹具自证有牙；模型产物 .gltf 与 .glb 双形态 validate 通过
- **规范体系**：`SPEC.md` 索引 + 七个规范分册（契约 / 红线 / 限制 / 台账 / 决策 / 标准）

## 📦 安装与部署

前提：Python 3.10+（验证于 3.11.2）。

**部署进代理技能库（复制方式，示例为 DSH）**：

```bash
cp -a skills/create-3d-model ~/.dsh/skills/
```

代理经技能目录自动发现（读 SKILL.md frontmatter）；其他代理宿主同理放入其技能目录。会话提到建模 / 按参考图建模 / gltf / 低模 / 贴图 / 导出等即触发。

**通用部署（脚本，任意代理宿主）**：

```bash
# 自动部署到本机已存在的候选技能目录（~/.dsh/skills、~/.config/opencode/skills）
python3 scripts/deploy_skill.py

# 或指定目标技能目录（其他宿主的路径见其文档）
python3 scripts/deploy_skill.py ~/.config/opencode/skills
```

脚本先删旧副本再整目录复制（幂等），部署后校验目标 SKILL.md 存在并打印落点；候选目录都不存在时退出码 2 并提示指定路径。

> 副本是快照而非源：工作区技能改动后须重拷同步（脚本或开发指南的命令均可；单一来源契约见 C-02）。

## 🚀 快速开始

1. 生成模型（产物写技能目录 `skills/create-3d-model/models/`，即「脚本上上级 models/」约定；
   复制脚本到工作区 `scripts/` 的新模型才写工作区 `models/`）：

   ```bash
   python3 skills/create-3d-model/scripts/make_3d_model.py
   # → skills/create-3d-model/models/chibi_girl.{gltf,bin,glb} + 贴图图集
   ```

2. 校验与渲染预览：

   ```bash
   M=skills/create-3d-model/models
   python3 skills/create-3d-model/scripts/gltf_tool.py validate $M/chibi_girl.gltf
   python3 skills/create-3d-model/scripts/render_gltf.py $M/chibi_girl.glb \
     /tmp/preview.png --az 0 --el 6 --dist 5 --target-y 1.1
   ```

3. 或直接对 AI 说「按这张图建个模型」「给模型导出 OBJ」——技能自动触发，AI 按 SKILL.md 的工作流操作。

## 📖 使用说明

- **操作手册**（部署、命令、编辑配方、排错表）：`docs/manual/manual.zh_CN.md`（英文：`docs/manual/manual.en.md`）
- **建模工作流与参数配方**：`skills/create-3d-model/SKILL.md`
- **规范索引与编号体系**：`SPEC.md`（分册地图在同文件）
- **契约 / 红线 / 限制 / 台账 / 决策**：`docs/spec/` 各分册
- **glTF 2.0 规范页码索引**：`docs/references/glTF-2.0-index.md`
- **变更记录**：`docs/changelog/changelog-v0.1.0.md`

标准工作流：拆参考图为部件表 → 改 `make_<name>_model.py` → 生成 → validate → 渲染预览迭代（一次只改一个参数）→ 按需导出。

### 数据与隐私

- 模型与纹理全部本地文件；无网络请求、无埋点、无账号系统
- 入库文档不写用户名与绝对家目录路径（占位符与 `~` 形态）

### 已知限制

- 预览渲染仅平直着色（无平滑法线 / 阴影），用于比例与配色校验，非成品视觉
- FBX 导出仅 ASCII 7.4，无二进制
- `models/` 不入库（可由脚本再生）
- 完整清单与接受理由见 `docs/spec/known-limitations.md`

## 🛠️ 开发指南

本仓库即技能的开发主场，围绕它组织：

| 路径 | 内容 |
| --- | --- |
| `skills/create-3d-model/` | 技能本体：SKILL.md + `scripts/`（五脚本，权威来源） |
| `docs/spec/` | 规范分册：契约、红线、限制、台账、标准；索引 `SPEC.md` |
| `scripts/` | 工作区文档门禁 `doc_guard.py` + 负向夹具；`deploy_skill.py`（通用部署）；`downsample_image.py`（图像降采样，Pillow） |
| `docs/references/` | glTF 2.0 规范 PDF + 页码索引（只读参考） |
| `assets/` | 参考图与 README 预览图 |
| `models/` | 模型产物（gitignore，可再生） |

```bash
# 工作区文档门禁
python3 scripts/doc_guard.py && python3 scripts/doc_guard.py --fixtures

# 技能改动后重拷同步部署副本
rm -rf ~/.dsh/skills/create-3d-model && \
  cp -a skills/create-3d-model ~/.dsh/skills/
```

README／文档中的截图统一经 `scripts/downsample_image.py` 处理到目标宽 480（源宽已 ≤480 的图原样保留，不放大）——Markdown 图片无法指定显示尺寸，降采样源图才能让各环境显示一致；Pillow 仅开发期依赖，不进运行时。

实现约束见 [AGENTS.md](AGENTS.md)；规范体系见 [SPEC.md](SPEC.md)（分册地图与编号体系）；决策史见 `docs/spec/decision-ledger.md`。

## 📄 许可证

木兰宽松许可证第2版（MulanPSL-2.0），详见 [LICENSE](LICENSE)。
