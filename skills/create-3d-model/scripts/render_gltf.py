#!/usr/bin/env python3
"""纯标准库软件光栅化渲染器：把 glTF/glb 渲染为 PNG 预览图。

用途：在没有 GPU/查看器的环境里核对模型几何与颜色。
实现要点：
- 用 gltf_tool.read_asset 载入资产，逐 primitive 读取 POSITION 与索引；
- look-at 相机 + 透视投影；z-buffer 消隐；
- 平直着色（face normal），双面光照（模型未写 NORMAL）；
- PNG 用 zlib + struct 手工编码。

用法::

    python3 render_gltf.py models/stylized_tree.glb models/preview.png
    python3 render_gltf.py file.glb out.png --az 30 --el 25 --dist 6
"""

from __future__ import annotations

import argparse
import math
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gltf_tool as gt
import png_util

Vec3 = tuple[float, float, float]


# --------------------------------------------------------------------------
# 向量与矩阵（4x4，行主序；点为列向量）
# --------------------------------------------------------------------------


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(a: Vec3) -> Vec3:
    m = math.sqrt(_dot(a, a)) or 1.0
    return (a[0] / m, a[1] / m, a[2] / m)


def look_at(eye: Vec3, target: Vec3, up: Vec3 = (0.0, 1.0, 0.0)) -> list[list[float]]:
    """构造视图矩阵（行主序 4x4）。"""
    z = _norm(_sub(eye, target))
    x = _norm(_cross(up, z))
    y = _cross(z, x)
    return [
        [x[0], x[1], x[2], -_dot(x, eye)],
        [y[0], y[1], y[2], -_dot(y, eye)],
        [z[0], z[1], z[2], -_dot(z, eye)],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _apply(m: list[list[float]], p: Vec3) -> Vec3:
    """4x4 矩阵作用于点。"""
    return tuple(
        sum(m[r][c] * p[c] for c in range(3)) + m[r][3] for r in range(3)
    )  # type: ignore[return-value]


# --------------------------------------------------------------------------
# 网格读取
# --------------------------------------------------------------------------


def _read_indices(asset: gt.GltfAsset, acc_idx: int) -> list[int]:
    """按访问器定义读取索引数组。"""
    acc = asset.doc["accessors"][acc_idx]
    bv = asset.doc["bufferViews"][acc["bufferView"]]
    data = asset.buffers[bv.get("buffer", 0)]
    size = gt.COMPONENT_TYPES[acc["componentType"]][1]
    fmt = {1: "B", 2: "H", 4: "I"}[size]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride") or size
    return [
        struct.unpack_from("<" + fmt, data, base + k * stride)[0]
        for k in range(acc["count"])
    ]


Prim = tuple[
    list[Vec3],
    list[int],
    list[float],
    list[tuple[float, float]] | None,
    tuple[int, int, bytearray] | None,
]


def _read_vec2(asset: gt.GltfAsset, acc_idx: int) -> list[tuple[float, float]]:
    """按访问器定义读取 VEC2/FLOAT 的 uv 数组。"""
    acc = asset.doc["accessors"][acc_idx]
    bv = asset.doc["bufferViews"][acc["bufferView"]]
    data = asset.buffers[bv.get("buffer", 0)]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride") or 8
    return [
        struct.unpack_from("<ff", data, base + k * stride)[:2]  # type: ignore[return-value]
        for k in range(acc["count"])
    ]


def _load_texture(asset: gt.GltfAsset) -> tuple[int, int, bytearray] | None:
    """解码资产内嵌的第一张 PNG 贴图；无贴图或解码失败返回 None。"""
    doc = asset.doc
    if not doc.get("images"):
        return None
    img = doc["images"][0]
    if "bufferView" not in img:
        return None
    bv = doc["bufferViews"][img["bufferView"]]
    data = asset.buffers[bv.get("buffer", 0)]
    start = bv.get("byteOffset", 0)
    blob = data[start : start + bv["byteLength"]]
    try:
        return png_util.decode_png(blob)
    except ValueError:
        return None


def collect_primitives(asset: gt.GltfAsset) -> list[Prim]:
    """收集所有 primitive：(顶点, 索引, baseColor, uvs, 贴图)。"""
    doc = asset.doc
    texture = _load_texture(asset)
    out: list[Prim] = []
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos_idx = prim.get("attributes", {}).get("POSITION")
            if pos_idx is None or "indices" not in prim:
                continue
            verts = gt.iter_float_vec3(asset, pos_idx)  # type: ignore[arg-type]
            if not verts:
                continue
            indices = _read_indices(asset, prim["indices"])
            mat = (
                doc.get("materials", [])[prim.get("material", 0)]
                if "material" in prim
                else {}
            )
            color = mat.get("pbrMetallicRoughness", {}).get(
                "baseColorFactor", [0.8, 0.8, 0.8, 1.0]
            )
            uvs: list[tuple[float, float]] | None = None
            uv_idx = prim.get("attributes", {}).get("TEXCOORD_0")
            if uv_idx is not None:
                uvs = _read_vec2(asset, uv_idx)
            out.append((list(verts), indices, list(color[:3]), uvs, texture))
    return out


def _parse_mtl(path: Path) -> dict[str, tuple[list[float], str | None]]:
    """解析 MTL：材质名 -> (Kd 线性色, map_Kd 贴图路径或 None)。"""
    mats: dict[str, tuple[list[float], str | None]] = {}
    current: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("newmtl "):
            current = line.split(None, 1)[1].strip()
            mats[current] = ([0.8, 0.8, 0.8], None)
        elif current and line.startswith("Kd "):
            vals = [float(x) for x in line.split()[1:4]]
            mats[current] = (vals, mats[current][1])
        elif current and line.startswith("map_Kd "):
            tex = line.split(None, 1)[1].strip()
            kd, _ = mats[current]
            mats[current] = (kd, tex)
    return mats


def load_obj(path: Path) -> list[Prim]:
    """解析 OBJ(+同目录/mtllib 的 MTL) 为可渲染 primitive 列表。

    面引用按 v/vt/vn 或 v//vn 处理；按 usemtl 分组；Kd 作线性色、
    map_Kd 解码为 sRGB 贴图（与 glTF 路径同一着色管线）。
    """
    vs: list[Vec3] = []
    uvs_all: list[tuple[float, float]] = []
    group_faces: dict[str, list[tuple[int, int | None]]] = {}
    order: list[str] = []
    current_mtl = "default"
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("v "):
            vs.append(tuple(float(x) for x in line.split()[1:4]))  # type: ignore[arg-type]
        elif line.startswith("vt "):
            # OBJ 规范 uv 原点在左下（v 向上）；本渲染器按 glTF 约定
            # 自上而下采样（v 向下，ty = v * th），读入时翻转 v 对齐
            uvs_all.append((float(line.split()[1]), 1.0 - float(line.split()[2])))
        elif line.startswith("usemtl "):
            current_mtl = line.split(None, 1)[1].strip()
            if current_mtl not in group_faces:
                group_faces[current_mtl] = []
                order.append(current_mtl)
        elif line.startswith("f "):
            group_faces.setdefault(current_mtl, [])
            if current_mtl not in order:
                order.append(current_mtl)
            corners: list[tuple[int, int | None]] = []
            for tok in line.split()[1:]:
                parts = tok.split("/")
                vi = int(parts[0]) - 1
                ti = int(parts[1]) - 1 if len(parts) > 1 and parts[1] else None
                corners.append((vi, ti))
            group_faces[current_mtl].append(corners)

    mtl_path = path.parent / (path.stem + ".mtl")
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("mtllib "):
            mtl_path = path.parent / line.split(None, 1)[1].strip()
            break
    mats = _parse_mtl(mtl_path) if mtl_path.exists() else {}
    tex_cache: dict[str, tuple[int, int, bytearray] | None] = {}

    out: list[Prim] = []
    for name in order:
        corners = group_faces.get(name, [])
        if not corners:
            continue
        indices = [vi for face in corners for vi, _ in face]
        kd, tex_name = mats.get(name, ([0.8, 0.8, 0.8], None))
        tex = None
        if tex_name:
            tex_file = path.parent / tex_name
            if str(tex_file) not in tex_cache:
                try:
                    tex_cache[str(tex_file)] = png_util.decode_png(
                        tex_file.read_bytes()
                    )
                except (OSError, ValueError):
                    tex_cache[str(tex_file)] = None
            tex = tex_cache[str(tex_file)]
        has_uv = all(ti is not None for face in corners for _, ti in face)
        out.append(
            (
                vs,
                indices,
                kd[:3] if len(kd) >= 3 else [0.8, 0.8, 0.8],
                uvs_all if has_uv else None,
                tex,
            )
        )
    return out


# --------------------------------------------------------------------------
# 光栅化
# --------------------------------------------------------------------------


def render(
    prims: list[Prim],
    eye: Vec3,
    target: Vec3,
    size: int,
    fov_deg: float,
) -> list[list[tuple[int, int, int]]]:
    """渲染场景为像素数组（含垂直渐变背景）。"""
    view = look_at(eye, target)
    f = 1.0 / math.tan(math.radians(fov_deg) / 2.0)
    half = size / 2.0
    near = 0.05
    light_world = _norm((0.45, 0.8, 0.55))
    # 把世界空间光方向变换到相机空间（只取视图矩阵旋转部分）
    light = _norm(
        tuple(sum(view[r][c] * light_world[c] for c in range(3)) for r in range(3))
    )

    image: list[list[tuple[int, int, int]]] = []
    zbuf: list[list[float]] = []
    for y in range(size):
        # 背景：浅灰蓝到白的垂直渐变
        t = y / max(size - 1, 1)
        bg = tuple(int(226 + (250 - 226) * t) for _ in range(3))
        row = [bg] * size
        image.append(row)
        zbuf.append([math.inf] * size)

    for verts, indices, color, uvs, tex in prims:
        cam = [_apply(view, v) for v in verts]
        for k in range(0, len(indices) - 2, 3):
            tri = [cam[indices[k]], cam[indices[k + 1]], cam[indices[k + 2]]]
            if any(-c[2] <= near for c in tri):
                continue  # 有顶点在近平面后：简单丢弃
            proj = []
            for c in tri:
                depth = -c[2]
                proj.append(
                    (
                        half + (c[0] * f / depth) * half,
                        half - (c[1] * f / depth) * half,
                        depth,
                    )
                )
            tri_uvs = None
            if uvs is not None:
                tri_uvs = [uvs[indices[k]], uvs[indices[k + 1]], uvs[indices[k + 2]]]
            _raster_triangle(image, zbuf, proj, tri, color, light, tri_uvs, tex)

    return image


def _raster_triangle(
    image: list[list[tuple[int, int, int]]],
    zbuf: list[list[float]],
    proj: list[tuple[float, float, float]],
    cam_tri: list[Vec3],
    color: list[float],
    light: Vec3,
    uvs: list[tuple[float, float]] | None,
    tex: tuple[int, int, bytearray] | None,
) -> None:
    """把单个三角形光栅化进图像与 z-buffer（平直着色、双面光照）。"""
    size = len(image)
    x0 = max(int(min(p[0] for p in proj)), 0)
    x1 = min(int(max(p[0] for p in proj)) + 1, size)
    y0 = max(int(min(p[1] for p in proj)), 0)
    y1 = min(int(max(p[1] for p in proj)) + 1, size)
    if x1 <= x0 or y1 <= y0:
        return

    # 相机空间面法线（视图为刚体变换，光照在相机空间计算）
    e1 = _sub(cam_tri[1], cam_tri[0])
    e2 = _sub(cam_tri[2], cam_tri[0])
    n = _norm(_cross(e1, e2))
    to_eye = _norm(_sub((0.0, 0.0, 0.0), cam_tri[0]))
    if _dot(n, to_eye) < 0:
        n = (-n[0], -n[1], -n[2])
    diff = 0.45 + 0.55 * max(_dot(n, _norm(light)), 0.0)

    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = proj
    denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(denom) < 1e-9:
        return
    for py in range(y0, y1):
        fy = py + 0.5
        for px in range(x0, x1):
            fx = px + 0.5
            w0 = ((by - cy) * (fx - cx) + (cx - bx) * (fy - cy)) / denom
            w1 = ((cy - ay) * (fx - cx) + (ax - cx) * (fy - cy)) / denom
            w2 = 1.0 - w0 - w1
            if w0 < 0 or w1 < 0 or w2 < 0:
                continue
            depth = w0 * az + w1 * bz + w2 * cz
            if depth >= zbuf[py][px]:
                continue
            zbuf[py][px] = depth
            shade = max(0.0, min(1.0, diff))
            if tex is not None and uvs is not None:
                # 重心坐标插值 uv 采样贴图（贴图即 sRGB 显示值，不再转换）
                tw, th, tdata = tex
                u = w0 * uvs[0][0] + w1 * uvs[1][0] + w2 * uvs[2][0]
                v = w0 * uvs[0][1] + w1 * uvs[1][1] + w2 * uvs[2][1]
                tx_ = min(tw - 1, max(0, int(u * tw)))
                ty_ = min(th - 1, max(0, int(v * th)))
                ti = (ty_ * tw + tx_) * 3
                image[py][px] = tuple(
                    max(0, min(255, int(round(tdata[ti + c] * shade))))
                    for c in range(3)
                )
            else:
                image[py][px] = tuple(
                    max(0, min(255, int(round(255 * _linear_to_srgb(c) * shade))))
                    for c in color
                )


def _linear_to_srgb(c: float) -> float:
    """线性分量转 sRGB 显示值（0-1）。"""
    if c <= 0.0031308:
        return c * 12.92
    return 1.055 * (c ** (1.0 / 2.4)) - 0.055


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def main() -> int:
    """解析参数并渲染输出 PNG。"""
    ap = argparse.ArgumentParser(description="glTF/glb 软件渲染预览")
    ap.add_argument("file", help="输入 .gltf/.glb")
    ap.add_argument("out", help="输出 .png")
    ap.add_argument("--size", type=int, default=720, help="画布边长")
    ap.add_argument("--az", type=float, default=35.0, help="相机方位角（度）")
    ap.add_argument("--el", type=float, default=22.0, help="相机仰角（度）")
    ap.add_argument("--dist", type=float, default=6.0, help="相机距离")
    ap.add_argument("--target-y", type=float, default=1.2, help="注视点高度")
    ap.add_argument("--fov", type=float, default=35.0, help="垂直视场角（度）")
    args = ap.parse_args()

    src = Path(args.file)
    if src.suffix.lower() == ".obj":
        prims = load_obj(src)
    else:
        prims = collect_primitives(gt.read_asset(src))
    if not prims:
        print("错误: 资产中没有可渲染的 primitive", file=sys.stderr)
        return 1

    az = math.radians(args.az)
    el = math.radians(args.el)
    target = (0.0, args.target_y, 0.0)
    eye = (
        target[0] + args.dist * math.cos(el) * math.sin(az),
        target[1] + args.dist * math.sin(el),
        target[2] + args.dist * math.cos(el) * math.cos(az),
    )
    rows = render(prims, eye, target, args.size, args.fov)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    png_util.write_png(out, rows)
    print(f"已渲染: {out} ({args.size}x{args.size}, {len(prims)} 个 primitive)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
