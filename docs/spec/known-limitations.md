# 已知限制（KL，有意接受不修）

[← SPEC 索引](../../SPEC.md)

| 编号 | 边界描述 | 为什么接受不修 | 影响范围／绕行方案 | 关联 |
| --- | --- | --- | --- | --- |
| KL-01 | render_gltf.py 仅平直着色预览：无平滑法线、阴影、背面剔除 | 足以校验比例/配色/贴图，最终视觉交给查看器 | 不作为成品视觉参考 | C-01 |
| KL-02 | FBX 导出仅 ASCII 7.4，无二进制 FBX | 主流导入器（Blender/Maya/Unity）均支持 ASCII | 需二进制时用 Blender 转存 | C-03 |
| KL-03 | models/ 不入库（.gitignore） | 全部产物可由脚本再生 | clone 后跑 make_* 重建 | D-02 |
| KL-04 | downsample_image.py 依赖 Pillow，运行环境未装 | 开发期工具，不进运行时依赖 | `uv run --with pillow` 执行 | D-03 |
| KL-05 | doc_guard.py 未接入 pre-commit/CI | 仓库尚未初始化，无挂点 | 当前手动运行 | OPEN-01 |