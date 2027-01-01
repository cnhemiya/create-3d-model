#!/usr/bin/env python3
"""程序化生成 Q 版女仆小女孩（glTF 2.0，高精度 + UV + 贴图版）。

参考工作区截图 截图_2026-12-25_12-11-47.png。相对纯几何版：
- 每个 primitive 增加 TEXCOORD_0（uv 与顶点同步生成，按部件重映射到图集子区）；
- 内置 1024x1024 程序化贴图图集（4x4 个 256 子图块）：蕾丝、裙装金边、
  围裙鲸鱼、脸部腮红嘴纹、发丝高光等，嵌入 GLB/gltf 的 buffer；
- 单一 Atlas 材质（baseColorTexture），颜色差异全部由 uv 区域决定；
- 腮红/嘴/眉毛/发丝高光改为贴图绘制，删除对应几何部件。

输出 chibi_girl.{gltf,bin,glb} + 贴图图集，落「脚本上上级 models/」
（本技能内即 skills/create-3d-model/models/）。
"""

from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gltf_tool as gt
import png_util

# --------------------------------------------------------------------------
# 贴图图集：4x4 个 256px 子图块（1024x1024，8-bit RGB）
# --------------------------------------------------------------------------

ATLAS_SIZE = 1024
TILE = 256

#: 图块名 -> (列, 行)
TILE_INDEX: dict[str, tuple[int, int]] = {
    "LACE": (0, 0),
    "SKIRT": (1, 0),
    "APRON": (2, 0),
    "FACE": (3, 0),
    "HAIR": (0, 1),
    "SKIN": (1, 1),
    "NAVY": (2, 1),
    "SOLE": (3, 1),
    "RIBBON": (0, 2),
    "GEM": (1, 2),
    "EYE": (2, 2),
    "IRIS": (3, 2),
    "HILITE": (0, 3),
    "FIN": (1, 3),
    "GOLD": (2, 3),
    "PLAIN": (3, 3),
}

#: 图块底色（#RRGGBB）
TILE_BASE: dict[str, str] = {
    "LACE": "#F4F2EC",
    "SKIRT": "#232F5B",
    "APRON": "#F4F2EC",
    "FACE": "#F8D8C6",
    "HAIR": "#3F6EC0",
    "SKIN": "#F8D8C6",
    "NAVY": "#232F5B",
    "SOLE": "#16203F",
    "RIBBON": "#2A3A78",
    "GEM": "#3D8BE0",
    "EYE": "#2F6FDE",
    "IRIS": "#1B4FB0",
    "HILITE": "#EAF2FF",
    "FIN": "#CFE0F2",
    "GOLD": "#C9A227",
    "PLAIN": "#F4F2EC",
}


def _hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def build_atlas() -> bytes:
    """绘制 1024x1024 贴图图集并返回 PNG 字节。"""
    buf = bytearray(ATLAS_SIZE * ATLAS_SIZE * 3)

    def put(x: int, y: int, c: tuple[int, int, int]) -> None:
        i = (y * ATLAS_SIZE + x) * 3
        buf[i : i + 3] = bytes(c)

    def fill_tile(tx: int, ty: int, c: tuple[int, int, int]) -> None:
        for y in range(TILE):
            row = (ty * TILE + y) * ATLAS_SIZE + tx * TILE
            for x in range(TILE):
                i = (row + x) * 3
                buf[i : i + 3] = bytes(c)

    def ell(
        tx: int,
        ty: int,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        c: tuple[int, int, int],
    ) -> None:
        """图块内实心椭圆。"""
        ox, oy = tx * TILE, ty * TILE
        for y in range(max(0, int(cy - ry)), min(TILE, int(cy + ry) + 1)):
            for x in range(max(0, int(cx - rx)), min(TILE, int(cx + rx) + 1)):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    put(ox + x, oy + y, c)

    def ell_ring(
        tx: int,
        ty: int,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        thick: float,
        c: tuple[int, int, int],
    ) -> None:
        """图块内椭圆环（描边）。"""
        ox, oy = tx * TILE, ty * TILE
        for y in range(
            max(0, int(cy - ry - thick)), min(TILE, int(cy + ry + thick) + 1)
        ):
            for x in range(
                max(0, int(cx - rx - thick)), min(TILE, int(cx + rx + thick) + 1)
            ):
                d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
                if 1.0 - thick / min(rx, ry) <= d <= 1.0 + thick / min(rx, ry):
                    put(ox + x, oy + y, c)

    lace_dark = _hex_rgb("#DFDAD0")
    gold = _hex_rgb("#C9A227")
    gem = _hex_rgb("#3D8BE0")
    hilite = _hex_rgb("#EAF2FF")
    blush = _hex_rgb("#F0A8A8")
    mouth_c = _hex_rgb("#8A5A5A")
    brow = _hex_rgb("#5A7FB8")
    hair_hi = _hex_rgb("#6E9BD8")
    navy = _hex_rgb("#232F5B")

    for tile, base in TILE_BASE.items():
        tx, ty = TILE_INDEX[tile]
        fill_tile(tx, ty, _hex_rgb(base))

    # LACE：扇贝蕾丝纹 + 点饰
    ltx, lty = TILE_INDEX["LACE"]
    for ry in (24, 88, 152, 216):
        for rx in range(0, TILE, 48):
            ell_ring(ltx, lty, rx + 24, ry, 20, 12, 2.5, lace_dark)
            ell(ltx, lty, rx + 24, ry + 30, 3, 3, lace_dark)
    # SKIRT：裙摆金边 + 金点饰
    stx, sty = TILE_INDEX["SKIRT"]
    for y in range(12, 30):
        for x in range(TILE):
            put(stx * TILE + x, sty * TILE + y, gold)
    for x in range(8, TILE, 16):
        ell(stx, sty, x, 56, 3, 3, gold)
    # APRON：边缘蕾丝 + 鲸鱼图案
    atx, aty = TILE_INDEX["APRON"]
    for rx in range(0, TILE, 40):
        ell_ring(atx, aty, rx + 20, 14, 16, 10, 2.0, lace_dark)
        ell_ring(atx, aty, rx + 20, 242, 16, 10, 2.0, lace_dark)
    ell(atx, aty, 128, 150, 46, 26, gem)  # 鲸身
    ell(atx, aty, 84, 140, 12, 8, gem)  # 尾鳍
    ell(atx, aty, 84, 158, 12, 8, gem)
    ell(atx, aty, 128, 104, 4, 6, hilite)  # 喷水
    ell(atx, aty, 138, 92, 3, 4, hilite)
    ell(atx, aty, 118, 92, 3, 4, hilite)
    ell(atx, aty, 150, 146, 3, 3, navy)  # 鲸眼
    # FACE：腮红 / 嘴 / 眉（球面 uv：脸正面 u=0.25 → x=64，赤道 v=0.5 → y=128）
    ftx, fty = TILE_INDEX["FACE"]
    ell(ftx, fty, 40, 150, 12, 8, blush)
    ell(ftx, fty, 88, 150, 12, 8, blush)
    ell(ftx, fty, 64, 168, 8, 4, mouth_c)
    ell_ring(ftx, fty, 40, 102, 10, 4, 2.0, brow)
    ell_ring(ftx, fty, 88, 102, 10, 4, 2.0, brow)
    # HAIR：头顶高光与发丝亮带
    htx, hty = TILE_INDEX["HAIR"]
    ell(htx, hty, 64, 36, 58, 22, hair_hi)
    ell(htx, hty, 168, 56, 36, 18, hair_hi)
    ell(htx, hty, 64, 150, 10, 64, hair_hi)
    ell(htx, hty, 100, 160, 8, 52, hair_hi)

    rows = [
        [
            (
                buf[(y * ATLAS_SIZE + x) * 3],
                buf[(y * ATLAS_SIZE + x) * 3 + 1],
                buf[(y * ATLAS_SIZE + x) * 3 + 2],
            )
            for x in range(ATLAS_SIZE)
        ]
        for y in range(ATLAS_SIZE)
    ]
    return png_util.encode_png(rows)


# --------------------------------------------------------------------------
# 几何生成器（pos / idx / uv 三者同步追加）
# --------------------------------------------------------------------------


def _ring(
    pos: list,
    uv: list,
    radius: float,
    y: float,
    seg: int,
    v: float,
) -> list[int]:
    """生成环形顶点并同步写入 uv（v 由调用方指定）。"""
    start = len(pos)
    for i in range(seg):
        a = 2.0 * math.pi * i / seg
        pos.append((radius * math.cos(a), y, radius * math.sin(a)))
        uv.append((i / seg, v))
    return list(range(start, start + seg))


def add_box(
    pos: list, idx: list, uv: list, center, size, rot_x_deg: float = 0.0
) -> None:
    """追加长方体，六个面各映射整块 uv 矩形。

    每面独立 4 顶点（每盒 24 顶点），避免 8 顶点共享被逐面覆写 uv 时互串
    （见 SKILL.md §5）；面的顶点顺序与绕序和旧实现一致。
    """
    cx, cy, cz = center
    hx, hy, hz = (s / 2.0 for s in size)
    phi = math.radians(rot_x_deg)
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    quads = [
        [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)],
        [(-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)],
        [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)],
        [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)],
        [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)],
        [(1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)],
    ]
    face_uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for quad in quads:
        base = len(pos)
        for (dx, dy, dz), fuv in zip(quad, face_uvs):
            y2 = dy * hy * cos_p - dz * hz * sin_p
            z2 = dy * hy * sin_p + dz * hz * cos_p
            pos.append((cx + dx * hx, cy + y2, cz + z2))
            uv.append(fuv)
        a, b, c, d = base, base + 1, base + 2, base + 3
        idx += [a, b, c, a, c, d]


def add_torus(
    pos: list, idx: list, uv: list, center, major, minor, seg_major=28, seg_minor=10
) -> None:
    """追加 Y 轴环面，uv 按 (大圆角, 小圆角) 展开。"""
    cx, cy, cz = center
    base = len(pos)
    for i in range(seg_major):
        a = 2.0 * math.pi * i / seg_major
        for j in range(seg_minor):
            b = 2.0 * math.pi * j / seg_minor
            r = major + minor * math.cos(b)
            pos.append(
                (cx + r * math.cos(a), cy + minor * math.sin(b), cz + r * math.sin(a))
            )
            uv.append((i / seg_major, j / seg_minor))
    for i in range(seg_major):
        i2 = (i + 1) % seg_major
        for j in range(seg_minor):
            j2 = (j + 1) % seg_minor
            a = base + i * seg_minor + j
            b = base + i2 * seg_minor + j
            c = base + i2 * seg_minor + j2
            d = base + i * seg_minor + j2
            idx += [a, b, c, a, c, d]


def add_ellipsoid(
    pos: list, idx: list, uv: list, center, radii, seg_lon: int = 20, seg_lat: int = 14
) -> None:
    """追加三轴椭球，uv 用球面展开（u=方位角/2π，v=极角/π）。"""
    cx, cy, cz = center
    rx, ry, rz = radii

    def put(x: float, y: float, z: float, u: float, v: float) -> int:
        pos.append((cx + x * rx, cy + y * ry, cz + z * rz))
        uv.append((u, v))
        return len(pos) - 1

    top = put(0.0, 1.0, 0.0, 0.0, 0.0)
    rings: list[list[int]] = []
    for j in range(1, seg_lat):
        phi = math.pi * j / seg_lat
        ring = []
        for i in range(seg_lon):
            a = 2.0 * math.pi * i / seg_lon
            ring.append(
                put(
                    math.sin(phi) * math.cos(a),
                    math.cos(phi),
                    math.sin(phi) * math.sin(a),
                    i / seg_lon,
                    j / seg_lat,
                )
            )
        rings.append(ring)
    bot = put(0.0, -1.0, 0.0, 0.0, 1.0)
    for i in range(seg_lon):
        j = (i + 1) % seg_lon
        idx += [top, rings[0][j], rings[0][i]]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(seg_lon):
            j = (i + 1) % seg_lon
            idx += [r0[i], r1[j], r1[i], r0[i], r0[j], r1[j]]
    last = rings[-1]
    for i in range(seg_lon):
        j = (i + 1) % seg_lon
        idx += [bot, last[i], last[j]]


def add_frustum(pos: list, idx: list, uv: list, r0, y0, r1, y1, seg=24) -> None:
    """追加带盖截锥；v 按高度线性映射（v=0 在裙摆底边）。"""
    b = _ring(pos, uv, r0, y0, seg, 0.0)
    t = _ring(pos, uv, r1, y1, seg, 1.0)
    cb = len(pos)
    pos.append((0.0, y0, 0.0))
    uv.append((0.5, 0.5))
    ct = len(pos)
    pos.append((0.0, y1, 0.0))
    uv.append((0.5, 0.5))
    for i in range(seg):
        j = (i + 1) % seg
        idx += [b[i], t[i], t[j], b[i], t[j], b[j]]
        idx += [cb, b[i], b[j]]
        idx += [ct, t[j], t[i]]


def _offset_cone(
    pos: list, idx: list, uv: list, cx, cz, r, y_top, y_apex, seg=10
) -> None:
    """竖直锥：底环 v=0、尖端 v=1。"""
    base = len(pos)
    for i in range(seg):
        a = 2.0 * math.pi * i / seg
        pos.append((cx + r * math.cos(a), y_top, cz + r * math.sin(a)))
        uv.append((i / seg, 0.0))
    apex = len(pos)
    pos.append((cx, y_apex, cz))
    uv.append((0.5, 1.0))
    for i in range(seg):
        j = (i + 1) % seg
        idx += [base + j, base + i, apex]


def _offset_cyl(pos: list, idx: list, uv: list, cx, cz, r, y0, y1, seg=12) -> None:
    """竖直带盖圆柱：底环 v=0、顶环 v=1、盖心 (0.5,0.5)。"""
    b = len(pos)
    for i in range(seg):
        a = 2.0 * math.pi * i / seg
        pos.append((cx + r * math.cos(a), y0, cz + r * math.sin(a)))
        uv.append((i / seg, 0.0))
    t = len(pos)
    for i in range(seg):
        a = 2.0 * math.pi * i / seg
        pos.append((cx + r * math.cos(a), y1, cz + r * math.sin(a)))
        uv.append((i / seg, 1.0))
    cb = len(pos)
    pos.append((cx, y0, cz))
    uv.append((0.5, 0.5))
    ct = len(pos)
    pos.append((cx, y1, cz))
    uv.append((0.5, 0.5))
    for i in range(seg):
        j = (i + 1) % seg
        idx += [b + i, t + i, t + j, b + i, t + j, b + j]
        idx += [cb, b + i, b + j]
        idx += [ct, t + j, t + i]


def add_sphere_uv(
    pos: list, idx: list, uv: list, radius, center, seg_lon=12, seg_lat=8
) -> None:
    """带 uv 的球（珠边/手等）。"""
    cx, cy, cz = center
    add_ellipsoid(
        pos, idx, uv, (cx, cy, cz), (radius, radius, radius), seg_lon, seg_lat
    )


# --------------------------------------------------------------------------
# 部件装配
# --------------------------------------------------------------------------


def _build_part(kind: str, pos: list, idx: list, uv: list) -> None:
    """按部件名追加几何与 uv。"""
    if kind == "hair_back":
        add_ellipsoid(pos, idx, uv, (0.0, 1.15, -0.20), (0.46, 0.85, 0.38), 22, 16)
    elif kind == "hair_cap":
        add_ellipsoid(pos, idx, uv, (0.0, 1.52, -0.08), (0.52, 0.50, 0.46), 26, 18)
    elif kind == "face":
        add_ellipsoid(pos, idx, uv, (0.0, 1.45, 0.06), (0.44, 0.44, 0.44), 26, 18)
    elif kind == "bangs":
        add_ellipsoid(pos, idx, uv, (0.0, 1.64, 0.16), (0.40, 0.26, 0.34), 22, 12)
        for x, z in (
            (-0.33, 0.33),
            (-0.20, 0.43),
            (-0.07, 0.47),
            (0.07, 0.47),
            (0.20, 0.43),
            (0.33, 0.33),
        ):
            _offset_cone(pos, idx, uv, x, z, 0.06, 1.58, 1.30, 8)
    elif kind == "side_locks":
        for sx in (-1, 1):
            _offset_cone(pos, idx, uv, sx * 0.46, 0.08, 0.13, 1.45, 0.55, 10)
            _offset_cone(pos, idx, uv, sx * 0.38, 0.20, 0.09, 1.50, 0.75, 10)
    elif kind == "tail_locks":
        for sx in (-1, 1):
            add_ellipsoid(
                pos, idx, uv, (sx * 0.44, 0.75, -0.02), (0.16, 0.30, 0.16), 14, 10
            )
            add_ellipsoid(
                pos, idx, uv, (sx * 0.50, 0.45, 0.06), (0.13, 0.26, 0.13), 14, 10
            )
            add_ellipsoid(
                pos, idx, uv, (sx * 0.46, 0.20, 0.14), (0.10, 0.20, 0.10), 12, 8
            )
    elif kind == "ear_fins":
        for sx in (-1, 1):
            _offset_cone(pos, idx, uv, sx * 0.52, -0.02, 0.12, 1.42, 1.10, 8)
    elif kind == "ear_fins_white":
        for sx in (-1, 1):
            _offset_cone(pos, idx, uv, sx * 0.56, 0.0, 0.07, 1.34, 1.14, 8)
    elif kind == "side_ribbons":
        for sx in (-1, 1):
            add_box(pos, idx, uv, (sx * 0.48, 1.60, 0.06), (0.12, 0.09, 0.07))
            add_box(pos, idx, uv, (sx * 0.50, 1.47, 0.06), (0.05, 0.16, 0.03), 15.0)
    elif kind == "headdress":
        add_torus(pos, idx, uv, (0.0, 1.86, 0.0), 0.33, 0.05, 28, 10)
        add_ellipsoid(pos, idx, uv, (0.0, 1.92, 0.0), (0.36, 0.12, 0.36), 24, 10)
    elif kind == "headdress_scallop":
        for i in range(18):
            a = 2.0 * math.pi * i / 18
            add_sphere_uv(
                pos,
                idx,
                uv,
                0.045,
                (0.40 * math.cos(a), 1.83, 0.40 * math.sin(a)),
                10,
                8,
            )
    elif kind == "ahoge":
        _offset_cone(pos, idx, uv, 0.03, 0.06, 0.035, 1.98, 2.22, 8)
    elif kind == "eyes":
        for sx in (-1, 1):
            add_ellipsoid(
                pos, idx, uv, (sx * 0.19, 1.43, 0.45), (0.10, 0.13, 0.06), 16, 12
            )
    elif kind == "iris":
        for sx in (-1, 1):
            add_ellipsoid(
                pos, idx, uv, (sx * 0.19, 1.42, 0.475), (0.065, 0.09, 0.05), 14, 10
            )
    elif kind == "eye_hi":
        for sx in (-1, 1):
            add_ellipsoid(
                pos, idx, uv, (sx * 0.165, 1.48, 0.50), (0.035, 0.045, 0.03), 10, 8
            )
            add_ellipsoid(
                pos, idx, uv, (sx * 0.215, 1.39, 0.50), (0.018, 0.022, 0.02), 8, 6
            )
    elif kind == "torso":
        _offset_cyl(pos, idx, uv, 0.0, 0.0, 0.20, 0.80, 1.12, 16)
    elif kind == "collar":
        add_torus(pos, idx, uv, (0.0, 1.14, 0.02), 0.15, 0.05, 20, 8)
    elif kind == "collar_points":
        for sx in (-1, 1):
            add_box(pos, idx, uv, (sx * 0.08, 1.10, 0.16), (0.07, 0.05, 0.02), -20.0)
    elif kind == "chest_ribbon":
        add_box(pos, idx, uv, (0.0, 1.06, 0.19), (0.10, 0.08, 0.05))
        for sx in (-1, 1):
            add_box(pos, idx, uv, (sx * 0.09, 1.06, 0.18), (0.08, 0.06, 0.04), 20.0)
            add_box(pos, idx, uv, (sx * 0.05, 0.97, 0.20), (0.04, 0.10, 0.02), 10.0)
    elif kind == "gem":
        add_ellipsoid(pos, idx, uv, (0.0, 1.06, 0.23), (0.04, 0.04, 0.04), 12, 8)
    elif kind == "apron_bib":
        add_box(pos, idx, uv, (0.0, 0.97, 0.20), (0.20, 0.16, 0.05))
    elif kind == "sleeves":
        for sx in (-1, 1):
            add_ellipsoid(
                pos, idx, uv, (sx * 0.25, 1.06, 0.0), (0.13, 0.11, 0.13), 16, 10
            )
    elif kind == "cuffs":
        for sx in (-1, 1):
            _offset_cyl(pos, idx, uv, sx * 0.27, 0.02, 0.08, 0.90, 0.99, 10)
    elif kind == "cuff_frill":
        for sx in (-1, 1):
            add_torus(pos, idx, uv, (sx * 0.27, 0.895, 0.02), 0.085, 0.028, 16, 6)
    elif kind == "arms":
        for sx in (-1, 1):
            _offset_cyl(pos, idx, uv, sx * 0.27, 0.02, 0.055, 0.70, 0.92, 10)
    elif kind == "hands":
        for sx in (-1, 1):
            add_sphere_uv(pos, idx, uv, 0.075, (sx * 0.27, 0.66, 0.02), 12, 8)
    elif kind == "skirt":
        add_frustum(pos, idx, uv, 0.46, 0.40, 0.20, 0.86, 24)
    elif kind == "skirt_trim":
        add_torus(pos, idx, uv, (0.0, 0.50, 0.0), 0.41, 0.016, 28, 6)
    elif kind == "skirt_frill":
        add_torus(pos, idx, uv, (0.0, 0.40, 0.0), 0.46, 0.07, 28, 10)
    elif kind == "apron_panel":
        add_box(pos, idx, uv, (0.0, 0.642, 0.352), (0.32, 0.42, 0.06), rot_x_deg=150.0)
    elif kind == "apron_lace":
        for xi in range(7):
            add_sphere_uv(pos, idx, uv, 0.03, (-0.15 + xi * 0.05, 0.824, 0.287), 10, 8)
    elif kind == "waist_frill":
        add_torus(pos, idx, uv, (0.0, 0.84, 0.0), 0.24, 0.035, 20, 8)
    elif kind == "legs":
        for sx in (-1, 1):
            _offset_cyl(pos, idx, uv, sx * 0.11, 0.0, 0.06, 0.12, 0.46, 10)
    elif kind == "sock_cuffs":
        for sx in (-1, 1):
            add_torus(pos, idx, uv, (sx * 0.11, 0.16, 0.0), 0.065, 0.022, 14, 6)
    elif kind == "shoes":
        for sx in (-1, 1):
            add_box(pos, idx, uv, (sx * 0.11, 0.06, 0.03), (0.16, 0.11, 0.26))
    elif kind == "shoe_straps":
        for sx in (-1, 1):
            add_box(pos, idx, uv, (sx * 0.11, 0.115, 0.05), (0.165, 0.03, 0.08))
    elif kind == "shoe_buckles":
        for sx in (-1, 1):
            add_box(pos, idx, uv, (sx * 0.11, 0.115, 0.10), (0.03, 0.022, 0.02))
    elif kind == "shoe_soles":
        for sx in (-1, 1):
            add_box(pos, idx, uv, (sx * 0.11, 0.015, 0.03), (0.17, 0.03, 0.27))
    else:
        raise ValueError(f"未知部件: {kind}")


# 部件表：(部件名, 图块名, 构造键)
_PART_SPECS: list[tuple[str, str, str]] = [
    ("HairBack", "HAIR", "hair_back"),
    ("HairCap", "HAIR", "hair_cap"),
    ("TailLocks", "HAIR", "tail_locks"),
    ("SideLocks", "HAIR", "side_locks"),
    ("EarFins", "FIN", "ear_fins"),
    ("EarFinsWhite", "LACE", "ear_fins_white"),
    ("Face", "FACE", "face"),
    ("Bangs", "HAIR", "bangs"),
    ("SideRibbons", "RIBBON", "side_ribbons"),
    ("Headdress", "LACE", "headdress"),
    ("HeaddressScallop", "LACE", "headdress_scallop"),
    ("Ahoge", "HAIR", "ahoge"),
    ("Eyes", "EYE", "eyes"),
    ("Iris", "IRIS", "iris"),
    ("EyeHighlights", "HILITE", "eye_hi"),
    ("Torso", "NAVY", "torso"),
    ("Collar", "LACE", "collar"),
    ("CollarPoints", "LACE", "collar_points"),
    ("ChestRibbon", "RIBBON", "chest_ribbon"),
    ("Gem", "GEM", "gem"),
    ("ApronBib", "LACE", "apron_bib"),
    ("Sleeves", "LACE", "sleeves"),
    ("Cuffs", "LACE", "cuffs"),
    ("CuffFrill", "LACE", "cuff_frill"),
    ("Arms", "SKIN", "arms"),
    ("Hands", "SKIN", "hands"),
    ("Skirt", "SKIRT", "skirt"),
    ("SkirtTrim", "GOLD", "skirt_trim"),
    ("SkirtFrill", "LACE", "skirt_frill"),
    ("WaistFrill", "LACE", "waist_frill"),
    ("ApronPanel", "APRON", "apron_panel"),
    ("ApronLace", "LACE", "apron_lace"),
    ("Legs", "SKIN", "legs"),
    ("SockCuffs", "LACE", "sock_cuffs"),
    ("Shoes", "NAVY", "shoes"),
    ("ShoeStraps", "LACE", "shoe_straps"),
    ("ShoeBuckles", "GOLD", "shoe_buckles"),
    ("ShoeSoles", "SOLE", "shoe_soles"),
]


def build_model() -> tuple[dict, bytes, bytes]:
    """生成带 UV 与贴图的模型：返回 (doc, bin, atlas_png)。"""
    pos: list = []
    idx: list = []
    uv: list = []
    parts: list[tuple[str, str, int, int, int, int]] = []
    for name, tile, kind in _PART_SPECS:
        v0, i0 = len(pos), len(idx)
        _build_part(kind, pos, idx, uv)
        parts.append((name, tile, v0, len(pos), i0, len(idx)))

    # uv 重映射到各自图块（0..1 -> 图块矩形）
    for name, tile, v0, v1, i0, i1 in parts:
        tx, ty = TILE_INDEX[tile]
        for k in range(v0, v1):
            u, v = uv[k]
            uv[k] = ((tx + u) / 4.0, (ty + v) / 4.0)
        del i0, i1

    atlas_png = build_atlas()

    # --- 打包二进制 ---
    pos_bytes = b"".join(struct.pack("<fff", *p) for p in pos)
    idx_sections: list[bytes] = []
    idx_offsets: list[int] = []
    cursor = 0
    for _, _, v0, _, i0, i1 in parts:
        local = [x - v0 for x in idx[i0:i1]]
        section = gt._pad(struct.pack(f"<{i1 - i0}H", *local), b"\x00")
        idx_offsets.append(cursor)
        idx_sections.append(section)
        cursor += len(section)
    idx_bytes = b"".join(idx_sections)

    uv_sections: list[bytes] = []
    uv_offsets: list[int] = []
    cursor = 0
    for _, _, v0, v1, _, _ in parts:
        section = gt._pad(
            struct.pack(
                f"<{2 * (v1 - v0)}f", *[c for k in range(v0, v1) for c in uv[k]]
            ),
            b"\x00",
        )
        uv_offsets.append(cursor)
        uv_sections.append(section)
        cursor += len(section)
    uv_bytes = b"".join(uv_sections)

    png_off = len(pos_bytes) + len(idx_bytes) + len(uv_bytes)
    png_off = (png_off + 3) // 4 * 4  # 图像 bufferView 4 字节对齐
    pad = b"\x00" * (png_off - (len(pos_bytes) + len(idx_bytes) + len(uv_bytes)))
    bin_data = pos_bytes + idx_bytes + uv_bytes + pad + atlas_png

    # --- bufferViews / accessors / primitives ---
    buffer_views: list[dict] = []
    accessors: list[dict] = []
    primitives: list[dict] = []
    for pi, (name, tile, v0, v1, i0, i1) in enumerate(parts):
        buffer_views.append(
            {
                "buffer": 0,
                "byteOffset": v0 * 12,
                "byteLength": (v1 - v0) * 12,
                "target": 34962,
            }
        )
        verts = pos[v0:v1]
        accessors.append(
            {
                "bufferView": len(buffer_views) - 1,
                "componentType": 5126,
                "count": v1 - v0,
                "type": "VEC3",
                "min": [min(p[k] for p in verts) for k in range(3)],
                "max": [max(p[k] for p in verts) for k in range(3)],
            }
        )
        pos_acc = len(accessors) - 1

        buffer_views.append(
            {
                "buffer": 0,
                "byteOffset": len(pos_bytes) + idx_offsets[pi],
                "byteLength": len(idx_sections[pi]),
                "target": 34963,
            }
        )
        accessors.append(
            {
                "bufferView": len(buffer_views) - 1,
                "componentType": 5123,
                "count": i1 - i0,
                "type": "SCALAR",
            }
        )
        idx_acc = len(accessors) - 1

        buffer_views.append(
            {
                "buffer": 0,
                "byteOffset": len(pos_bytes) + len(idx_bytes) + uv_offsets[pi],
                "byteLength": len(uv_sections[pi]),
            }
        )
        accessors.append(
            {
                "bufferView": len(buffer_views) - 1,
                "componentType": 5126,
                "count": v1 - v0,
                "type": "VEC2",
            }
        )
        uv_acc = len(accessors) - 1

        primitives.append(
            {
                "attributes": {"POSITION": pos_acc, "TEXCOORD_0": uv_acc},
                "indices": idx_acc,
                "material": 0,
                "mode": 4,
            }
        )

    # 图像 bufferView（PNG 整体作为一个 bufferView）
    buffer_views.append(
        {
            "buffer": 0,
            "byteOffset": png_off,
            "byteLength": len(atlas_png),
        }
    )
    img_view = len(buffer_views) - 1

    doc: dict = {
        "asset": {"version": "2.0", "generator": "make_3d_model.py"},
        "scene": 0,
        "scenes": [{"name": "ChibiGirlScene", "nodes": [0]}],
        "nodes": [{"name": "ChibiGirl", "mesh": 0}],
        "meshes": [{"name": "ChibiGirl", "primitives": primitives}],
        "materials": [
            {
                "name": "AtlasMaterial",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.9,
                    # 规范：baseColorTexture 必须在 pbrMetallicRoughness 内，
                    # 放材质顶层会被 Blender 等解析器忽略 → 白模
                    "baseColorTexture": {"index": 0, "texCoord": 0},
                },
                "doubleSided": True,
            }
        ],
        "samplers": [
            {"magFilter": 9729, "minFilter": 9729, "wrapS": 33071, "wrapT": 33071}
        ],
        "textures": [{"sampler": 0, "source": 0}],
        "images": [{"bufferView": img_view, "mimeType": "image/png"}],
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"uri": "chibigirl.bin", "byteLength": len(bin_data)}],
    }
    return doc, bin_data, atlas_png


def main() -> int:
    """写盘：脚本上上级 models/ → chibi_girl.{gltf,bin,glb} + atlas.png。"""
    out_dir = Path(__file__).resolve().parent.parent / "models"
    out_dir.mkdir(parents=True, exist_ok=True)
    doc, bin_data, atlas_png = build_model()

    bin_path = out_dir / doc["buffers"][0]["uri"]
    bin_path.write_bytes(bin_data)
    (out_dir / "chibi_girl_atlas.png").write_bytes(atlas_png)
    gltf_path = out_dir / "chibi_girl.gltf"
    gltf_path.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    glb_doc = json.loads(json.dumps(doc))
    glb_doc["buffers"][0].pop("uri", None)
    gt.write_glb(glb_doc, bin_data, out_dir / "chibi_girl.glb")

    verts = sum(a["count"] for a in doc["accessors"] if a.get("type") == "VEC3")
    tris = sum(
        doc["accessors"][p["indices"]]["count"] // 3
        for m in doc["meshes"]
        for p in m["primitives"]
    )
    print(f"已生成: {gltf_path}")
    print(f"已生成: {bin_path.name}")
    print(f"已生成: {out_dir / 'chibi_girl.glb'}")
    print(f"已生成: {(out_dir / 'chibi_girl_atlas.png').name} (1024x1024 图集)")
    print(f"顶点 {verts} / 三角形约 {tris}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
