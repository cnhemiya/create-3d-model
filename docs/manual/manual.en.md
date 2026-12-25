# create-3d-model Operations Manual (en)

[← README](../../README.md) | [← SPEC index](../../SPEC.md)

Applies to version 0.1.0 (read via `cat VERSION`). This manual covers deployment, commands,
editing recipes, preview iteration, export interoperability, and a troubleshooting table.
Normative facts live in the `docs/spec/` volumes; the workflow lives in
`skills/create-3d-model/SKILL.md`.

## 1. Deployment

### 1.1 Copy deployment (DSH example)

```bash
cp -a skills/create-3d-model ~/.dsh/skills/
```

Agents discover the skill through its directory (SKILL.md frontmatter); other hosts work
the same way in their own skill directories.

### 1.2 General deploy script

```bash
python3 scripts/deploy_skill.py             # auto-deploy to existing candidate directories
python3 scripts/deploy_skill.py <TARGET>    # explicit skill directory for other hosts
```

Behavior: removes the old copy, then copies the whole directory (idempotent); verifies the
target SKILL.md and prints the destination.
Exit codes: 0 success; 1 a candidate exists but deployment failed (read-only / permissions);
2 no candidate exists (asks for a target path).

> The copy is a snapshot, not the source: re-run the sync after changing the skill (contract C-02).

## 2. Command Reference

Run from the workspace root; `SK = skills/create-3d-model/scripts`.

### 2.1 Modeling & validation (gltf_tool.py)

```bash
python3 $SK/gltf_tool.py inspect  models/chibi_girl.glb   # summary: object counts / bounds / materials
python3 $SK/gltf_tool.py validate models/chibi_girl.gltf  # structural validation (.glb too)
python3 $SK/gltf_tool.py convert  a.gltf b.glb            # convert both ways (by extension)
python3 $SK/gltf_tool.py create   out/cube                # sample cube trio (.gltf/.bin/.glb)
python3 $SK/gltf_tool.py dump     models/chibi_girl.gltf  # pretty-print the JSON
```

Exit codes: 0 pass / 1 validation or I/O error / 2 argument error.

### 2.2 Preview rendering (render_gltf.py)

```bash
python3 $SK/render_gltf.py models/chibi_girl.glb out.png \
  --az 0 --el 6 --dist 5 --target-y 1.1 --fov 40 --size 720
```

- Inputs: `.gltf` / `.glb` / `.obj` (OBJ uses MTL Kd and map_Kd textures)
- `--az/--el` azimuth/elevation (degrees), `--dist` camera distance, `--target-y` look-at
  height, `--size` canvas edge
- Embedded textures are decoded and sampled; the preview is flat-shaded (KL-01), not final
  visuals

### 2.3 Export (export_mesh.py)

```bash
python3 $SK/export_mesh.py models/chibi_girl.glb \
  --obj models/chibi_girl.obj --fbx models/chibi_girl.fbx
```

The OBJ ships with a same-directory `.mtl` and `texture_0.png` (embedded texture extracted);
FBX is ASCII 7.4, single Mesh (KL-02).

### 2.4 Other tools

```bash
python3 skills/create-3d-model/scripts/make_girl_model.py    # generate model + atlas
python3 scripts/downsample_image.py assets/x.png 480 [--out y.png]  # downsample (Pillow)
python3 scripts/doc_guard.py [--fixtures]                    # documentation gate / fixtures
```

## 3. Editing Recipes

### 3.1 Recolor a part

Textured colors come from atlas tiles: change `TILE_BASE` base colors or paint in
`build_atlas()`; a part switches tiles via the second column of `_PART_SPECS`. Only
non-textured materials use linear `baseColorFactor` (R-03).

### 3.2 Add / modify a part

1. Add `(name, tile, build-key)` to `_PART_SPECS`;
2. Add a branch in `_build_part()` calling the constructor;
3. Constructors keep **pos / idx / uv appended in lockstep**; indices are global and get
   remapped per primitive at pack time (R-02).

### 3.3 Rescale

Only touch center / radii / size / seg parameters in `_build_part()`; change one variable
at a time so failures are attributable.

### 3.4 New model

```bash
cp skills/create-3d-model/scripts/make_girl_model.py scripts/make_<name>_model.py
```

Rewrite `_PART_SPECS` and `_build_part()`; note artifacts land in "models/ two levels above
the script".

### 3.5 Edit the atlas

Paint with ellipse / ellipse-ring / row-band primitives in `build_atlas()`; map tile
coordinates via `TILE_INDEX`; face front = u 0.25, equator v 0.5; skirt v=0 sits at the
bottom edge (top of the tile).

## 4. Preview Iteration Workflow

generate → validate → render → read_image self-check → change one parameter → rerun.
Symptom → fix quick reference:

| Symptom | Fix |
| --- | --- |
| face shows as a single band | move hair cap back, flatten its rz |
| eyes covered by bangs | move spikes outward/up or shrink radius |
| headdress looks like a chef hat | shrink torus minor, lower ellipsoid ry |
| accessory floats off the body | `add_box(rot_x_deg=…)` to follow the slope |
| lower face too dark | renderer ambient term 0.45 |
| trim hidden by frill | raise the ring y above the frill top |

## 5. Export & Interop

- Move/copy OBJ together with its `.mtl` and `texture_0.png`
- FBX is ASCII 7.4 only; convert via Blender when binary is required (TBD-01, pending
  real-importer verification)
- Post-export self-check: OBJ face index out-of-range count = 0; FBX `Vertices` component
  count = 3 × vertex count

## 6. Troubleshooting Table

| Symptom | Cause | Fix |
| --- | --- | --- |
| validate reports index out of range | shared vertex array not remapped | confirm `build_gltf` remapping (R-02) |
| `struct.error: not an integer` | tuples leaked into idx | append integers one by one: `idx += [a, b, c]` |
| `add_sphere` missing argument | squash has no default | pass squash explicitly |
| models/ artifacts missing | make_* writes models/ above the script | check invocation path or move artifacts |
| OBJ renders without texture | texture_0.png not beside the OBJ | keep them in the same directory |
| uv/black read-only cache | uv cache directory read-only | `export UV_CACHE_DIR=$(mktemp -d)/uv-cache` |
| test artifacts vanish | /tmp cleared between bash calls | put artifacts in the workspace and clean up |
| deploy exit 1 | candidate directory read-only / permissions | check permissions or specify a target |
| deploy exit 2 | no candidate directory exists | specify a target skill directory |
| gate reports dangling number | number undefined in any volume | add the defining row or fix the reference |

## 7. Gates & Release

```bash
python3 scripts/doc_guard.py && python3 scripts/doc_guard.py --fixtures
uv run --with black black -q <changed scripts>
python3 -m compileall -q scripts skills/create-3d-model/scripts
```

The version lives in `VERSION`; on release, sync the SPEC.md "current baseline" line and the
git tag (effective once the repository is initialized).

## 8. Related Documents

- Workflow and trigger conditions: `skills/create-3d-model/SKILL.md`
- Spec index / contracts / redlines / limitations / ledgers: `SPEC.md` and `docs/spec/`
- glTF 2.0 spec page index: `docs/references/glTF-2.0-资料索引.md`
- Chinese manual: `docs/manual/manual.zh_CN.md`