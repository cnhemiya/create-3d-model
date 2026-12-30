# create-3d-model

Language: [中文](README.md) | English

[![Version](https://img.shields.io/badge/version-0.1.5-blue)](VERSION)
[![License](https://img.shields.io/badge/license-MulanPSL--2.0-green)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

> Let AI build glTF 2.0 models directly: decompose reference images into a parts table, generate procedurally, validate structure, render software previews, UV texture atlas, and OBJ/FBX export — all in pure Python standard library.

create-3d-model is a general AI skill (Agent Skills format) and its accompanying toolchain: it lets AI decompose reference images/screenshots into a parts table (name + color + geometry), generate `.gltf`/`.glb` programmatically (with UV and texture atlas), render previews with a pure-standard-library software rasterizer for visual verification, and export OBJ/FBX. The skill directory is self-contained (SKILL.md + five scripts), pure standard library (Pillow only for dev-time downsampling), and copy-and-usable on any machine with Python 3.10+.

![Front preview of the chibi maid-girl model (procedurally generated, textured)](assets/dsh-girl-preview.png)
![Reference image (web image; character design belongs to its original source)](assets/dsh-girl.png)

Note: dsh-girl is modeled from a web image — the character design belongs to the original source; this repo contains only the modeling/rendering toolchain artifacts.

## ✨ Features

- **Five-script toolchain**: `make_3d_model.py` parts-table-driven generation / `gltf_tool.py` read & validate (`inspect` / `validate` / `convert` / `create` / `dump`) / `render_gltf.py` software-render preview (samples embedded textures) / `export_mesh.py` OBJ+MTL and ASCII FBX export / `png_util.py` PNG encode & decode
- **UV + texture atlas**: a 1024 atlas of 4×4 tiles distinguished by UV regions (lace / skirt gold trim / apron whale / face / hair sheen), embedded in the GLB buffer under a single Atlas material
- **Self-contained, zero runtime dependencies**: the skill directory ships every script; no pip, no venv, copy to deploy (Pillow only for the dev-time `downsample_image.py`)
- **Gate protection**: `doc_guard.py` documentation gate (dead links / dangling numbers / status words / version consistency) plus 5 negative fixtures that prove it has teeth; model artifacts pass `validate` in both .gltf and .glb forms
- **Spec system**: `SPEC.md` index plus seven spec volumes (contracts / redlines / limitations / ledgers / standards)

## 📦 Install & Deploy

Prerequisite: Python 3.10+ (verified on 3.11.2).

**Deploy into an agent skill library (copy; DSH example)**:

```bash
cp -a skills/create-3d-model ~/.dsh/skills/
```

Agents discover the skill through its directory (SKILL.md frontmatter); other agent hosts work the same way in their own skill directories. Sessions mentioning modeling / reference-image modeling / gltf / low-poly / texture / export trigger it.

**General deploy (script, any agent host)**:

```bash
# auto-deploy to skill directories that already exist on this machine
# (~/.dsh/skills, ~/.config/opencode/skills)
python3 scripts/deploy_skill.py

# or target a specific skill directory (see that host's docs for paths)
python3 scripts/deploy_skill.py ~/.config/opencode/skills
```

The script removes the old copy then copies the whole directory (idempotent), verifies the target SKILL.md exists and prints the destination; when no candidate directory exists it exits 2 and asks for a target path.

> The copy is a snapshot, not the source: after changing the skill in this workspace, re-copy to sync (either command above; single-source contract C-02).

## 🚀 Quick Start

1. Generate the model (artifacts land in `skills/create-3d-model/models/`, i.e. the
   "models/ two levels above the script" convention; only new models copied into
   workspace `scripts/` write into workspace `models/`):

   ```bash
   python3 skills/create-3d-model/scripts/make_3d_model.py
   # → skills/create-3d-model/models/chibi_girl.{gltf,bin,glb} + texture atlas
   ```

2. Validate and render a preview:

   ```bash
   M=skills/create-3d-model/models
   python3 skills/create-3d-model/scripts/gltf_tool.py validate $M/chibi_girl.gltf
   python3 skills/create-3d-model/scripts/render_gltf.py $M/chibi_girl.glb \
     /tmp/preview.png --az 0 --el 6 --dist 5 --target-y 1.1
   ```

3. Or just tell AI "model this image" / "export OBJ" — the skill triggers automatically and AI follows the SKILL.md workflow.

## 📖 Usage

- **Operations manual** (deploy, commands, editing recipes, troubleshooting): `docs/manual/manual.en.md` (Chinese: `docs/manual/manual.zh_CN.md`)
- **Modeling workflow and parameter recipes**: `skills/create-3d-model/SKILL.md`
- **Spec index and numbering system**: `SPEC.md` (volume map inside)
- **Contracts / redlines / limitations / ledgers / decisions**: the volumes under `docs/spec/`
- **glTF 2.0 spec page index**: `docs/references/glTF-2.0-index.md`
- **Changelog**: `docs/changelog/` (directory, one file per version)

Standard workflow: decompose the reference image into a parts table → edit `make_<name>_model.py` → generate → validate → iterate on the rendered preview (change one parameter at a time) → export if needed.

### Data & Privacy

- Models and textures are all local files; no network requests, no telemetry, no accounts
- Committed docs carry no username or absolute home paths (placeholders and `~` form)

### Known Limitations

- Preview rendering is flat-shaded only (no smooth normals / shadows); it verifies proportions and colors, not final visuals
- FBX export is ASCII 7.4 only, no binary
- `models/` is not committed (regenerable by script)
- Full list with acceptance reasons: `docs/spec/known-limitations.md`

## 🛠️ Development Guide

This repo is the development home of the skill and is organized around it:

| Path | Content |
| --- | --- |
| `skills/create-3d-model/` | the skill itself: SKILL.md + `scripts/` (five scripts, authoritative source) |
| `docs/spec/` | spec volumes: contracts, redlines, limitations, ledgers, standards; index `SPEC.md` |
| `scripts/` | workspace documentation gate `doc_guard.py` + negative fixtures; `deploy_skill.py` (general deploy); `downsample_image.py` (image downsampling, Pillow) |
| `docs/references/` | glTF 2.0 spec PDF + page index (read-only reference) |
| `assets/` | reference images and README previews |
| `models/` | model artifacts (gitignored, regenerable) |

```bash
# workspace documentation gate
python3 scripts/doc_guard.py && python3 scripts/doc_guard.py --fixtures

# re-sync the deployed copy after changing the skill
rm -rf ~/.dsh/skills/create-3d-model && \
  cp -a skills/create-3d-model ~/.dsh/skills/
```

Screenshots in README/docs are all processed by `scripts/downsample_image.py` to target width 480 (sources already ≤480 are kept as-is, never upscaled) — Markdown images cannot specify display size, so downsampling the source keeps display consistent across environments; Pillow is a dev-time-only dependency, not runtime.

Implementation constraints: [AGENTS.md](AGENTS.md); spec system: [SPEC.md](SPEC.md) (volume map and numbering); decision history: `docs/spec/decision-ledger.md`.

## 📄 License

Mulan Permissive License 2 (MulanPSL-2.0); see [LICENSE](LICENSE).
