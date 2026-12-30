# 变更记录 v0.1.3

[← README](../../README.md) ｜ [← SPEC 索引](../../SPEC.md) ｜ [← v0.1.2](changelog-v0.1.2.md)

日期：2026-12-30 ｜ 对应 tag：v0.1.3（取数：`git rev-list -n1 v0.1.3`）

## 中文

### 变更

- **GLB BIN chunk 常量字节序修正**（`gltf_tool.py`）：`CHUNK_TYPE_BIN`
  由 `0x4E494221`（小端写出字节 `!BIN`）改为 `0x004E4942`（规范字节
  `BIN\0`，glTF 2.0 §4.4.3，p.74–75）。旧常量下校验器与写入器虽自洽，
  但产出的 GLB 不合规范，且外部工具（如 three.js r147 GLTFExporter）
  产出的 GLB 其 BIN chunk 被当作未知类型忽略 → buffer 长度 0 →
  全部 bufferView 越界报错。只改常量，未放宽校验。
- **`export_mesh.py` 贴图读取兼容两种写法**：`baseColorTexture` 的规范
  位置在 `pbrMetallicRoughness` 下（§3.9.2 p.57 / §5.22 p.109），此前只
  读材质顶层；现兼容顶层与嵌套两种写法，规范嵌套材质的 OBJ/MTL 正常
  输出 `map_Kd`。
- 两处修复先由其他会话落在系统技能副本 `~/.dsh/skills/create-3d-model`
  （排查背景为 three.js r147 导出管线互操作），本次回填工作区权威副本，
  经 `deploy_skill.py` 重同步并 cmp 同源（C-02）。
- 旧工具链产出的 .glb（chunk 类型字节 `!BIN`）在新校验器下不再通过，
  按 R-01 重生成技能模板产物 `chibi_girl.{gltf,bin,glb}` 与图集。

### 验证

- 旧 GLB 复验：修复后校验器报 115 个 bufferView 越界（buffer 长度 0），
  证实旧常量写出的 chunk 类型不合规范
- 重生成后 `validate` 对 .gltf/.glb 双通过；`inspect` 7491 顶点/约 14512
  三角形，与模板基线一致
- 新 GLB BIN chunk 类型字节实测 `BIN\x00`
- 导出双路径测试：顶层与嵌套 `baseColorTexture` 均产出
  `map_Kd texture_0.png` 并提取贴图；OBJ 面索引越界 0；FBX
  `Vertices`=22473=3×7491、`PolygonVertexIndex`=43536=3×14512、
  `UV`=87072=2×43536（ByPolygonVertex 映射）
- `python3 scripts/doc_guard.py` 与 `--fixtures` 全 0；black --check 与
  `python3 -m compileall` 通过
- 系统技能副本重部署：全目录 `diff -rq` 无差异，五脚本＋SKILL.md cmp
  同源（C-02）；系统副本 `validate` 重生成 GLB 通过

## English

### Changed

- **GLB BIN chunk constant byte order fixed** (`gltf_tool.py`):
  `CHUNK_TYPE_BIN` changed from `0x4E494221` (little-endian bytes `!BIN`)
  to `0x004E4942` (spec bytes `BIN\0`, glTF 2.0 §4.4.3, p.74–75). The old
  constant kept validator and writer self-consistent but non-compliant:
  GLBs produced by external tools (e.g. three.js r147 GLTFExporter) had
  their BIN chunk ignored as unknown → buffer length 0 → every bufferView
  out of range. Constant-only fix; validation not relaxed.
- **`export_mesh.py` accepts both texture reference forms**: `baseColorTexture`
  canonically lives under `pbrMetallicRoughness` (§3.9.2 p.57 / §5.22
  p.109); previously only the material top level was read. Both forms now
  resolve, so spec-nested materials export `map_Kd` correctly.
- Both fixes first landed in the system skill copy `~/.dsh/skills/create-3d-model`
  (found while debugging a three.js r147 export pipeline); back-ported to the
  authoritative workspace copy and re-synced via `deploy_skill.py`, verified
  same-source with cmp (C-02).
- GLBs produced by the old toolchain (chunk type bytes `!BIN`) no longer
  validate; skill template artifacts `chibi_girl.{gltf,bin,glb}` and the
  atlas regenerated per R-01.

### Verified

- Old GLB re-check: fixed validator reports 115 out-of-range bufferViews
  (buffer length 0), confirming the old chunk type was non-compliant
- After regeneration: `validate` passes for both .gltf/.glb; `inspect` shows
  7491 vertices / ~14512 triangles, matching the template baseline
- New GLB BIN chunk type bytes measured as `BIN\x00`
- Export dual-path test: top-level and nested `baseColorTexture` both emit
  `map_Kd texture_0.png` with the texture extracted; OBJ face index
  out-of-range 0; FBX `Vertices`=22473=3×7491, `PolygonVertexIndex`=43536=3×14512,
  `UV`=87072=2×43536 (ByPolygonVertex mapping)
- `doc_guard.py` and `--fixtures` all green; black --check and
  `python3 -m compileall` pass
- System skill copy redeployed: full-tree `diff -rq` clean, all five scripts
  plus SKILL.md same-source via cmp (C-02); system copy `validate` passes
  on the regenerated GLB