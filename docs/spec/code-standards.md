# 代码规范（code-standards）

[← SPEC 索引](../../SPEC.md)

适用于 `skills/create-3d-model/scripts/` 与 `scripts/` 的全部 Python：

- **依赖**：运行时纯标准库；Pillow 仅 `downsample_image.py`（开发期，D-03）。
- **版本与风格**：Python ≥ 3.10 类型注解（原生语法 `list[str]`/`X | None`）；
  black 行宽 88；Google 风格中文 docstring；命名 snake_case / PascalCase / UPPER_SNAKE_CASE。
- **glTF 约定**：右手系 +Y 上、米；索引按 primitive 重映射（R-02）；
  不写 NORMAL（默认平直着色）；材质 `doubleSided: true`；
  baseColorFactor 线性值：`c <= 0.04045 ? c/12.92 : ((c+0.055)/1.055)**2.4`（R-03）；
  bufferView/accessor 4 字节对齐；GLB 的 buffer[0] 不带 uri。
- **新模型脚本**：复制技能内 `make_girl_model.py` 改 `_PART_SPECS` 与几何参数，
  不动打包/图集逻辑；构造器保持 pos/idx/uv 同步追加。
- **改动后必跑**：`black -q`、`python3 -m compileall`、冒烟（build → validate →
  render → export 任跑其相关项）；副本同源检查见 C-02。
- **环境坑**：/tmp 每次 bash 调用间清理；uv 缓存只读需
  `export UV_CACHE_DIR=$(mktemp -d)/uv-cache`；退出码 0 ≠ 做了事，验证副作用。