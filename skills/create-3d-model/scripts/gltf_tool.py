#!/usr/bin/env python3
"""glTF 2.0 读写工具（仅用 Python 标准库）。

支持 .gltf（JSON + 外部 .bin/图像）与 .glb（单文件二进制容器）两种形态，
依据 Khronos《glTF 2.0 Specification》（2021-10-11，199 页）实现：

- inspect  读取并打印资产概要（节点/网格/材质/动画统计与包围盒）
- validate 结构校验（引用完整性、bufferView/accessor 越界、索引范围等）
- convert  .gltf <-> .glb 互转（按扩展名自动判断方向）
- create   生成示例资产：带 PBR 材质的单位立方体（.gltf + .glb）
- dump     打印美化后的 glTF JSON

用法示例::

    python3 gltf_tool.py create out/cube
    python3 gltf_tool.py inspect out/cube.glb
    python3 gltf_tool.py validate out/cube.gltf
    python3 gltf_tool.py convert out/cube.gltf out/cube.glb
"""

from __future__ import annotations

import argparse
import base64
import json
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# --------------------------------------------------------------------------
# 规范常量（glTF 2.0 Specification §5 / Appendix A）
# --------------------------------------------------------------------------

GLB_MAGIC = 0x46546C67  # "glTF"
CHUNK_TYPE_JSON = 0x4E4F534A  # "JSON"
CHUNK_TYPE_BIN = 0x004E4942  # "BIN\0"（小端读取；原常量 0x4E494221 字节序写反）

#: componentType -> (英文名, 单分量字节数)
COMPONENT_TYPES: dict[int, tuple[str, int]] = {
    5120: ("BYTE", 1),
    5121: ("UNSIGNED_BYTE", 1),
    5122: ("SHORT", 2),
    5123: ("UNSIGNED_SHORT", 2),
    5125: ("UNSIGNED_INT", 4),
    5126: ("FLOAT", 4),
}

#: 访问器类型 -> 分量数
ACCESSOR_TYPES: dict[str, int] = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT2": 4,
    "MAT3": 9,
    "MAT4": 16,
}

#: 图元绘制模式
PRIMITIVE_MODES: dict[int, str] = {
    0: "POINTS",
    1: "LINES",
    2: "LINE_LOOP",
    3: "LINE_STRIP",
    4: "TRIANGLES",
    5: "TRIANGLE_STRIP",
    6: "TRIANGLE_FAN",
}

#: bufferView.target 合法值
BUFFER_VIEW_TARGETS: dict[int, str] = {
    34962: "ARRAY_BUFFER",
    34963: "ELEMENT_ARRAY_BUFFER",
}

#: 动画通道可插值路径
ANIMATION_PATHS: dict[str, str] = {
    "translation": "vec3",
    "rotation": "vec4",
    "scale": "vec3",
    "weights": "scalar",
}

#: 图像媒体类型 -> 建议文件扩展名
IMAGE_MIME_EXTENSIONS: dict[str, str] = {
    "image/png": "png",
    "image/jpeg": "jpg",
}


@dataclass
class GltfAsset:
    """载入内存的 glTF 资产。

    Attributes:
        source: 源文件路径（内存构造时为 None）。
        doc: glTF 根 JSON 对象。
        buffers: 每个 buffer 对象的二进制数据（GLB 中为 BIN chunk）。
        is_glb: 是否来自 GLB 容器。
        base_dir: 解析相对 URI 的基准目录。
    """

    source: Path | None
    doc: dict[str, Any]
    buffers: list[bytes]
    is_glb: bool = False
    base_dir: Path | None = None


# --------------------------------------------------------------------------
# 读取：.gltf 与 .glb
# --------------------------------------------------------------------------


def _decode_data_uri(uri: str) -> bytes:
    """解码 ``data:[<mediatype>][;base64],<data>`` 形式的 URI。

    Args:
        uri: 完整 data URI。

    Returns:
        解码后的字节数据。

    Raises:
        ValueError: 缺少逗号分隔符或 base64 标记无法识别。
    """
    header, _, payload = uri.partition(",")
    if not _:
        raise ValueError(f"data URI 缺少逗号分隔符: {uri[:64]}...")
    if header.endswith(";base64") or ";base64" in header:
        return base64.b64decode(payload)
    # 百分号编码的文本型 data URI（glTF 中少见）
    from urllib.parse import unquote_to_bytes

    return unquote_to_bytes(payload)


def _parse_glb(raw: bytes, source: Path | None) -> GltfAsset:
    """解析 GLB 容器（Specification Chapter 4，p.73）。

    Args:
        raw: GLB 完整字节。
        source: 源文件路径，仅用于记录。

    Returns:
        解析后的 GltfAsset。

    Raises:
        ValueError: magic、版本或 chunk 结构不合法。
    """
    if len(raw) < 12:
        raise ValueError("GLB 文件不足 12 字节头部")
    magic, version, total = struct.unpack_from("<III", raw, 0)
    if magic != GLB_MAGIC:
        raise ValueError(f"GLB magic 不合法: 0x{magic:08X}")
    if version != 2:
        raise ValueError(f"仅支持 GLB version 2，实际为 {version}")
    if total != len(raw):
        raise ValueError(f"GLB 头部长度 {total} 与文件长度 {len(raw)} 不一致")

    doc: dict[str, Any] = {}
    bin_chunk = b""
    offset = 12
    while offset < len(raw):
        if offset + 8 > len(raw):
            raise ValueError("GLB chunk 头部被截断")
        chunk_len, chunk_type = struct.unpack_from("<II", raw, offset)
        offset += 8
        chunk = raw[offset : offset + chunk_len]
        if len(chunk) != chunk_len:
            raise ValueError("GLB chunk 数据被截断")
        offset += chunk_len
        if chunk_type == CHUNK_TYPE_JSON:
            doc = json.loads(chunk.decode("utf-8").rstrip(" \x00"))
        elif chunk_type == CHUNK_TYPE_BIN:
            bin_chunk = chunk
        # 未知类型 chunk 按规范应被忽略
    if not doc:
        raise ValueError("GLB 缺少 JSON chunk")

    # GLB 中 buffer[0] 隐含为 BIN chunk（§3.6.1.2）
    buffers = list(doc.get("buffers", []))
    if buffers and buffers[0].get("uri") is None:
        buffers[0]["byteLength"] = len(bin_chunk)
    asset_buffers = [bin_chunk] + [b"" for _ in buffers[1:]]
    return GltfAsset(
        source=source,
        doc=doc,
        buffers=asset_buffers,
        is_glb=True,
        base_dir=source.parent if source else None,
    )


def read_asset(path: Path) -> GltfAsset:
    """读取 .gltf 或 .glb 文件到内存。

    外部 buffer 与图像按 §2.8（p.21）的 URI 规则解析：
    data URI 直接解码，相对路径相对 gltf 文件所在目录。

    Args:
        path: 输入文件路径。

    Returns:
        GltfAsset 实例。

    Raises:
        FileNotFoundError: 文件不存在。
        ValueError: 格式不合法或引用的外部资源缺失。
    """
    raw = path.read_bytes()
    # 以内容判定而非仅依赖扩展名：GLB 以 "glTF" 开头
    if raw[:4] == b"glTF" or path.suffix.lower() == ".glb":
        return _parse_glb(raw, path)

    doc = json.loads(raw.decode("utf-8"))
    buffers: list[bytes] = []
    for i, buf in enumerate(doc.get("buffers", [])):
        uri = buf.get("uri")
        if uri is None:
            buffers.append(b"")  # 裸 .gltf 中出现无 uri 的 buffer 属异常
            continue
        if uri.startswith("data:"):
            buffers.append(_decode_data_uri(uri))
        else:
            ref = path.parent / uri.split("#", 1)[0]
            if not ref.exists():
                raise ValueError(f"buffer[{i}] 引用的文件不存在: {ref}")
            buffers.append(ref.read_bytes())
    return GltfAsset(source=path, doc=doc, buffers=buffers, base_dir=path.parent)


# --------------------------------------------------------------------------
# 数据访问辅助
# --------------------------------------------------------------------------


def _accessor_element_size(doc: dict[str, Any], idx: int) -> int:
    """计算访问器单元素字节数；非法定义返回 0。"""
    acc = doc.get("accessors", [])[idx] if idx < len(doc.get("accessors", [])) else None
    if not isinstance(acc, dict):
        return 0
    comp = COMPONENT_TYPES.get(acc.get("componentType", -1))
    n = ACCESSOR_TYPES.get(acc.get("type", ""), 0)
    if comp is None or n == 0:
        return 0
    return comp[1] * n


def iter_float_vec3(asset: GltfAsset, acc_idx: int) -> list[tuple[float, float, float]]:
    """按访问器定义从 buffer 中读取 VEC3/FLOAT 数据。

    尊重 bufferView.byteStride（§3.6.2.4，p.35）；不满足条件时返回空列表。

    Args:
        asset: 已载入资产。
        acc_idx: accessor 索引。

    Returns:
        顶点坐标列表；不可读时为空。
    """
    doc = asset.doc
    acc = doc.get("accessors", [])[acc_idx]
    if (
        acc.get("componentType") != 5126
        or acc.get("type") != "VEC3"
        or "bufferView" not in acc
    ):
        return []
    bv = doc["bufferViews"][acc["bufferView"]]
    data = (
        asset.buffers[bv["buffer"]] if bv.get("buffer", 0) < len(asset.buffers) else b""
    )
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride", 12)  # 紧密排列时步长即 12
    count = acc.get("count", 0)
    out: list[tuple[float, float, float]] = []
    for i in range(count):
        start = base + i * stride
        if start + 12 > len(data):
            break
        out.append(struct.unpack_from("<fff", data, start))
    return out


def compute_bounds(asset: GltfAsset) -> tuple[list[float], list[float]] | None:
    """计算全资产 POSITION 包围盒（优先用 accessor 的 min/max，p.38）。

    逐 primitive 聚合：任一 primitive 有 min/max 用之，否则从顶点数据计算；
    多个 primitive 之间取逐元素 min/max 合并。

    Returns:
        (min, max) 各为 [x, y, z]；无任何 POSITION 数据时返回 None。
    """
    doc = asset.doc
    mins: list[float] | None = None
    maxs: list[float] | None = None
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos_idx = prim.get("attributes", {}).get("POSITION")
            if pos_idx is None or pos_idx >= len(doc.get("accessors", [])):
                continue
            acc = doc["accessors"][pos_idx]
            if "min" in acc and "max" in acc:
                lo, hi = list(acc["min"]), list(acc["max"])
            else:
                pts = iter_float_vec3(asset, pos_idx)
                if not pts:
                    continue
                lo = [min(p[k] for p in pts) for k in range(3)]
                hi = [max(p[k] for p in pts) for k in range(3)]
            if mins is None:
                mins, maxs = lo, hi
            else:
                for k in range(3):
                    mins[k] = min(mins[k], lo[k])
                    maxs[k] = max(maxs[k], hi[k])
    if mins is not None and maxs is not None:
        return mins, maxs
    return None


# --------------------------------------------------------------------------
# 校验
# --------------------------------------------------------------------------


def validate_asset(asset: GltfAsset) -> tuple[list[str], list[str]]:
    """对资产做结构校验（规范第 5 章属性参考，p.76）。

    检查项：asset.version、各资源引用完整性、bufferView/accessor 越界、
    byteStride 对齐、图元索引范围、动画采样器一致性、场景根引用等。

    Args:
        asset: 已载入资产。

    Returns:
        (errors, warnings) 两个消息列表；errors 非空即校验失败。
    """
    errors: list[str] = []
    warnings: list[str] = []
    doc = asset.doc

    def check_ref(name: str, arr: list[Any], idx: Any) -> bool:
        """检查索引引用；返回被引用对象是否存在。"""
        if idx is None:
            return True
        if not isinstance(idx, int) or idx < 0 or idx >= len(arr):
            errors.append(f"{name} 引用越界: {idx}")
            return False
        return True

    # --- 根对象与 asset ---
    if not isinstance(doc.get("asset"), dict):
        errors.append("缺少必填的 asset 对象")
    else:
        if doc["asset"].get("version") != "2.0":
            errors.append(
                f"asset.version 应为 \"2.0\"，实际 {doc['asset'].get('version')!r}"
            )

    arrays = {
        "buffers": doc.get("buffers", []),
        "bufferViews": doc.get("bufferViews", []),
        "accessors": doc.get("accessors", []),
        "meshes": doc.get("meshes", []),
        "materials": doc.get("materials", []),
        "nodes": doc.get("nodes", []),
        "skins": doc.get("skins", []),
        "animations": doc.get("animations", []),
        "samplers": doc.get("samplers", []),
        "textures": doc.get("textures", []),
        "images": doc.get("images", []),
        "cameras": doc.get("cameras", []),
        "scenes": doc.get("scenes", []),
    }

    # --- buffer / bufferView ---
    for i, bv in enumerate(arrays["bufferViews"]):
        b_idx = bv.get("buffer", 0)
        if not check_ref(f"bufferViews[{i}].buffer", arrays["buffers"], b_idx):
            continue
        if b_idx >= len(asset.buffers):
            errors.append(f"bufferViews[{i}] 引用了未载入的 buffer[{b_idx}]")
            continue
        avail = len(asset.buffers[b_idx])
        end = bv.get("byteOffset", 0) + bv.get("byteLength", 0)
        if end > avail:
            errors.append(
                f"bufferViews[{i}] 越界: offset+length={end} > buffer 长度 {avail}"
            )
        stride = bv.get("byteStride")
        if stride is not None and stride % 4 != 0:
            errors.append(f"bufferViews[{i}].byteStride={stride} 不是 4 的倍数")
        if bv.get("target") is not None and bv["target"] not in BUFFER_VIEW_TARGETS:
            errors.append(f"bufferViews[{i}].target={bv['target']} 非法")

    # --- accessor ---
    for i, acc in enumerate(arrays["accessors"]):
        if acc.get("componentType") not in COMPONENT_TYPES:
            errors.append(
                f"accessors[{i}].componentType={acc.get('componentType')} 非法"
            )
        if acc.get("type") not in ACCESSOR_TYPES:
            errors.append(f"accessors[{i}].type={acc.get('type')!r} 非法")
        bv_idx = acc.get("bufferView")
        if bv_idx is None:
            continue  # 稀疏访问器可无主 bufferView
        if not check_ref(f"accessors[{i}].bufferView", arrays["bufferViews"], bv_idx):
            continue
        bv = arrays["bufferViews"][bv_idx]
        esize = _accessor_element_size(doc, i)
        if esize:
            need = acc.get("byteOffset", 0) + acc.get("count", 0) * esize
            if need > bv.get("byteLength", 0):
                errors.append(
                    f"accessors[{i}] 越界: 需要 {need} 字节，"
                    f"bufferView 仅 {bv.get('byteLength')} 字节"
                )
        if "min" in acc or "max" in acc:
            if not ("min" in acc and "max" in acc):
                warnings.append(f"accessors[{i}] 只有 min 或 max 之一")

    # --- mesh primitive ---
    for mi, mesh in enumerate(arrays["meshes"]):
        for pi, prim in enumerate(mesh.get("primitives", [])):
            attrs = prim.get("attributes", {})
            if "POSITION" not in attrs:
                errors.append(f"meshes[{mi}].primitives[{pi}] 缺少 POSITION")
                continue
            pos_idx = attrs["POSITION"]
            check_ref(
                f"meshes[{mi}].primitives[{pi}].POSITION", arrays["accessors"], pos_idx
            )
            mode = prim.get("mode", 4)
            if mode not in PRIMITIVE_MODES:
                errors.append(f"meshes[{mi}].primitives[{pi}].mode={mode} 非法")
            check_ref(
                f"meshes[{mi}].primitives[{pi}].material",
                arrays["materials"],
                prim.get("material"),
            )
            idx_acc = prim.get("indices")
            if idx_acc is not None and check_ref(
                f"meshes[{mi}].primitives[{pi}].indices", arrays["accessors"], idx_acc
            ):
                acc = arrays["accessors"][idx_acc]
                if acc.get("componentType") not in (5121, 5123, 5125):
                    errors.append(
                        f"meshes[{mi}].primitives[{pi}].indices "
                        f"componentType={acc.get('componentType')} 应为无符号整型"
                    )
                # 索引值范围检查（数据可读时）
                if isinstance(acc.get("bufferView"), int):
                    bv = arrays["bufferViews"][acc["bufferView"]]
                    if isinstance(bv, dict) and 0 <= bv.get("buffer", 0) < len(
                        asset.buffers
                    ):
                        data = asset.buffers[bv["buffer"]]
                        base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                        comp = COMPONENT_TYPES.get(acc.get("componentType", -1))
                        fmt = {1: "B", 2: "H", 4: "I"}[comp[1] if comp else 1]
                        pos_count = (
                            arrays["accessors"][pos_idx].get("count", 0)
                            if isinstance(pos_idx, int)
                            and pos_idx < len(arrays["accessors"])
                            else 0
                        )
                        for k in range(acc.get("count", 0)):
                            off = base + k * comp[1]
                            if off + comp[1] > len(data):
                                break
                            v = struct.unpack_from("<" + fmt, data, off)[0]
                            if pos_count and v >= pos_count:
                                errors.append(
                                    f"meshes[{mi}].primitives[{pi}] 索引值 {v} "
                                    f"超出顶点数 {pos_count}"
                                )
                                break
            for t in prim.get("targets", []):
                for name, t_idx in t.items():
                    check_ref(
                        f"meshes[{mi}].primitives[{pi}].targets.{name}",
                        arrays["accessors"],
                        t_idx,
                    )

    # --- node / scene / skin ---
    for ni, node in enumerate(arrays["nodes"]):
        for c in node.get("children", []):
            check_ref(f"nodes[{ni}].children", arrays["nodes"], c)
        check_ref(f"nodes[{ni}].mesh", arrays["meshes"], node.get("mesh"))
        check_ref(f"nodes[{ni}].camera", arrays["cameras"], node.get("camera"))
        check_ref(f"nodes[{ni}].skin", arrays["skins"], node.get("skin"))
        mat = node.get("matrix")
        if mat is not None and (not isinstance(mat, list) or len(mat) != 16):
            errors.append(f"nodes[{ni}].matrix 长度应为 16")
    for si, skin in enumerate(arrays["skins"]):
        for j in skin.get("joints", []):
            check_ref(f"skins[{si}].joints", arrays["nodes"], j)
        check_ref(
            f"skins[{si}].inverseBindMatrices",
            arrays["accessors"],
            skin.get("inverseBindMatrices"),
        )
    for sci, scene in enumerate(arrays["scenes"]):
        for n in scene.get("nodes", []):
            check_ref(f"scenes[{sci}].nodes", arrays["nodes"], n)
    if "scene" in doc:
        check_ref("scene（默认场景）", arrays["scenes"], doc["scene"])

    # --- animation ---
    for ai, anim in enumerate(arrays["animations"]):
        for ci, ch in enumerate(anim.get("channels", [])):
            s_idx = ch.get("sampler")
            if not check_ref(
                f"animations[{ai}].channels[{ci}].sampler",
                anim.get("samplers", []),
                s_idx,
            ):
                continue
            path = ch.get("target", {}).get("path")
            if path not in ANIMATION_PATHS:
                errors.append(
                    f"animations[{ai}].channels[{ci}].target.path={path!r} 非法"
                )
            check_ref(
                f"animations[{ai}].channels[{ci}].target.node",
                arrays["nodes"],
                ch.get("target", {}).get("node"),
            )
        for smi, sm in enumerate(anim.get("samplers", [])):
            interp = sm.get("interpolation", "LINEAR")
            if interp not in ("LINEAR", "STEP", "CUBICSPLINE"):
                errors.append(
                    f"animations[{ai}].samplers[{smi}].interpolation={interp!r} 非法"
                )
            check_ref(
                f"animations[{ai}].samplers[{smi}].input",
                arrays["accessors"],
                sm.get("input"),
            )
            check_ref(
                f"animations[{ai}].samplers[{smi}].output",
                arrays["accessors"],
                sm.get("output"),
            )

    # --- texture / sampler / image ---
    for ti, tex in enumerate(arrays["textures"]):
        check_ref(f"textures[{ti}].sampler", arrays["samplers"], tex.get("sampler"))
        check_ref(f"textures[{ti}].source", arrays["images"], tex.get("source"))
    for ii, img in enumerate(arrays["images"]):
        if img.get("uri") is None and img.get("bufferView") is None:
            errors.append(f"images[{ii}] 缺少 uri 或 bufferView")
        check_ref(
            f"images[{ii}].bufferView", arrays["bufferViews"], img.get("bufferView")
        )

    # --- extensionsUsed 一致性 ---
    used = set(doc.get("extensionsUsed", []))
    for key in ("buffers", "bufferViews", "accessors", "meshes", "materials", "nodes"):
        for i, obj in enumerate(arrays[key]):
            if isinstance(obj, dict) and "extensions" in obj:
                for ext in obj["extensions"]:
                    if ext not in used:
                        warnings.append(
                            f"{key}[{i}] 使用扩展 {ext} 但未列入 extensionsUsed"
                        )
    return errors, warnings


# --------------------------------------------------------------------------
# 概要输出
# --------------------------------------------------------------------------


def inspect_asset(asset: GltfAsset) -> str:
    """生成资产概要文本（节点/网格/材质/动画统计与包围盒）。"""
    doc = asset.doc
    lines: list[str] = []
    name = asset.source.name if asset.source else "<内存资产>"
    kind = "GLB 二进制容器" if asset.is_glb else "glTF（JSON + 外部资源）"
    lines.append(f"文件: {name}")
    lines.append(f"形态: {kind}")
    a = doc.get("asset", {})
    lines.append(
        f"asset: version={a.get('version')} generator={a.get('generator')!r} "
        f"minVersion={a.get('minVersion')!r}"
    )
    lines.append(
        "对象统计: "
        + ", ".join(
            f"{k}={len(doc.get(k, []))}"
            for k in (
                "scenes",
                "nodes",
                "meshes",
                "materials",
                "accessors",
                "bufferViews",
                "buffers",
                "images",
                "textures",
                "samplers",
                "skins",
                "animations",
                "cameras",
            )
            if doc.get(k)
        )
    )
    if doc.get("extensionsUsed"):
        lines.append(f"extensionsUsed: {', '.join(doc['extensionsUsed'])}")
    if doc.get("extensionsRequired"):
        lines.append(f"extensionsRequired: {', '.join(doc['extensionsRequired'])}")

    bounds = compute_bounds(asset)
    if bounds:
        lo, hi = bounds
        lines.append(
            f"包围盒: min=[{lo[0]:g}, {lo[1]:g}, {lo[2]:g}] "
            f"max=[{hi[0]:g}, {hi[1]:g}, {hi[2]:g}]"
        )

    for i, mesh in enumerate(doc.get("meshes", [])):
        tris = sum(
            p.get("indices") is not None
            and doc["accessors"][p["indices"]].get("count", 0) // 3
            for p in mesh.get("primitives", [])
        )
        verts = sum(
            doc["accessors"][p["attributes"]["POSITION"]].get("count", 0)
            for p in mesh.get("primitives", [])
            if "POSITION" in p.get("attributes", {})
        )
        lines.append(
            f"  mesh[{i}] {mesh.get('name', '')!r}: {len(mesh.get('primitives', []))} "
            f"个图元, {verts} 顶点, 约 {tris} 三角形"
        )
    for i, mat in enumerate(doc.get("materials", [])):
        pbr = mat.get("pbrMetallicRoughness", {})
        lines.append(
            f"  material[{i}] {mat.get('name', '')!r}: "
            f"baseColorFactor={pbr.get('baseColorFactor', [1, 1, 1, 1])}, "
            f"alphaMode={mat.get('alphaMode', 'OPAQUE')}"
        )
    for i, anim in enumerate(doc.get("animations", [])):
        lines.append(
            f"  animation[{i}] {anim.get('name', '')!r}: "
            f"{len(anim.get('channels', []))} 通道, "
            f"{len(anim.get('samplers', []))} 采样器"
        )
    return "\n".join(lines)


# --------------------------------------------------------------------------
# 写入：GLB 与 glTF
# --------------------------------------------------------------------------


def _pad(data: bytes, fill: bytes, multiple: int = 4) -> bytes:
    """按规范把 chunk/文件补齐到 multiple 字节对齐（JSON 用空格，BIN 用 \\0）。"""
    rem = len(data) % multiple
    return data if rem == 0 else data + fill * (multiple - rem)


def write_glb(doc: dict[str, Any], bin_data: bytes, out: Path) -> None:
    """把 JSON 与二进制数据写为 GLB 文件（Chapter 4，p.73）。

    Args:
        doc: glTF 根 JSON（buffers[0] 不应带 uri）。
        bin_data: BIN chunk 内容。
        out: 输出路径。
    """
    json_bytes = _pad(
        json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
        b" ",
    )
    bin_bytes = _pad(bin_data, b"\x00")
    with out.open("wb") as f:
        f.write(struct.pack("<III", GLB_MAGIC, 2, 0))  # 总长度占位
        f.write(struct.pack("<II", len(json_bytes), CHUNK_TYPE_JSON))
        f.write(json_bytes)
        if bin_bytes:
            f.write(struct.pack("<II", len(bin_bytes), CHUNK_TYPE_BIN))
            f.write(bin_bytes)
        total = f.tell()
        f.seek(8)
        f.write(struct.pack("<I", total))


def create_cube() -> tuple[dict[str, Any], bytes]:
    """生成示例资产：带 PBR 材质的单位立方体（24 顶点、36 索引）。

    Returns:
        (glTF JSON 文档, 二进制 buffer 数据)。JSON 中 buffers[0].uri
        为占位名 "cube.bin"，写 GLB 时应去掉 uri。
    """
    # 6 个面：(法线, 4 个角点按外视 CCW 排列)，立方体范围 [-0.5, 0.5]^3
    faces: list[tuple[tuple[float, float, float], list[tuple[float, float, float]]]] = [
        (
            (0, 0, 1),
            [(-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5)],
        ),
        (
            (0, 0, -1),
            [
                (0.5, -0.5, -0.5),
                (-0.5, -0.5, -0.5),
                (-0.5, 0.5, -0.5),
                (0.5, 0.5, -0.5),
            ],
        ),
        (
            (1, 0, 0),
            [(0.5, -0.5, 0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (0.5, 0.5, 0.5)],
        ),
        (
            (-1, 0, 0),
            [
                (-0.5, -0.5, -0.5),
                (-0.5, -0.5, 0.5),
                (-0.5, 0.5, 0.5),
                (-0.5, 0.5, -0.5),
            ],
        ),
        (
            (0, 1, 0),
            [(-0.5, 0.5, 0.5), (0.5, 0.5, 0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5)],
        ),
        (
            (0, -1, 0),
            [
                (-0.5, -0.5, -0.5),
                (0.5, -0.5, -0.5),
                (0.5, -0.5, 0.5),
                (-0.5, -0.5, 0.5),
            ],
        ),
    ]
    positions: list[tuple[float, float, float]] = []
    normals: list[tuple[float, float, float]] = []
    indices: list[int] = []
    for normal, corners in faces:
        base = len(positions)
        positions.extend(corners)
        normals.extend([normal] * 4)
        indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])

    # 打包二进制：positions(N) | normals(N) | indices(uint16, 4 字节对齐)
    pos_bytes = struct.pack(
        f"<{len(positions) * 3}f", *[c for p in positions for c in p]
    )
    nrm_bytes = struct.pack(f"<{len(normals) * 3}f", *[c for n in normals for c in n])
    idx_bytes = struct.pack(f"<{len(indices)}H", *indices)
    idx_bytes = _pad(idx_bytes, b"\x00")
    bin_data = pos_bytes + nrm_bytes + idx_bytes

    doc: dict[str, Any] = {
        "asset": {"version": "2.0", "generator": "gltf_tool.py create"},
        "scene": 0,
        "scenes": [{"name": "CubeScene", "nodes": [0]}],
        "nodes": [{"name": "Cube", "mesh": 0, "translation": [0.0, 0.5, 0.0]}],
        "meshes": [
            {
                "name": "Cube",
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1},
                        "indices": 2,
                        "material": 0,
                        "mode": 4,  # TRIANGLES
                    }
                ],
            }
        ],
        "materials": [
            {
                "name": "CubeMaterial",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.2, 0.6, 1.0, 1.0],
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.7,
                },
                "doubleSided": False,
            }
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": len(positions),
                "type": "VEC3",
                "min": [-0.5, -0.5, -0.5],
                "max": [0.5, 0.5, 0.5],
            },
            {
                "bufferView": 1,
                "componentType": 5126,
                "count": len(normals),
                "type": "VEC3",
            },
            {
                "bufferView": 2,
                "componentType": 5123,
                "count": len(indices),
                "type": "SCALAR",
            },
        ],
        "bufferViews": [
            {
                "buffer": 0,
                "byteOffset": 0,
                "byteLength": len(pos_bytes),
                "target": 34962,
            },
            {
                "buffer": 0,
                "byteOffset": len(pos_bytes),
                "byteLength": len(nrm_bytes),
                "target": 34962,
            },
            {
                "buffer": 0,
                "byteOffset": len(pos_bytes) + len(nrm_bytes),
                "byteLength": len(idx_bytes),
                "target": 34963,
            },
        ],
        "buffers": [{"uri": "cube.bin", "byteLength": len(bin_data)}],
    }
    return doc, bin_data


def cmd_create(prefix: Path) -> int:
    """生成示例立方体并写为 .gltf(+.bin) 与 .glb。"""
    doc, bin_data = create_cube()
    prefix.parent.mkdir(parents=True, exist_ok=True)

    gltf_path = prefix.with_suffix(".gltf")
    bin_path = prefix.with_suffix(".bin")
    bin_path.write_bytes(bin_data)
    gltf_doc = json.loads(json.dumps(doc))  # 深拷贝
    gltf_doc["buffers"][0]["uri"] = bin_path.name
    gltf_path.write_text(
        json.dumps(gltf_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    glb_path = prefix.with_suffix(".glb")
    glb_doc = json.loads(json.dumps(doc))
    glb_doc["buffers"][0].pop("uri", None)  # GLB 中 buffer[0] 隐含于 BIN chunk
    write_glb(glb_doc, bin_data, glb_path)

    print(f"已生成: {gltf_path} + {bin_path.name}")
    print(f"已生成: {glb_path}")
    return 0


# --------------------------------------------------------------------------
# 转换：.gltf <-> .glb
# --------------------------------------------------------------------------


def _gltf_to_glb(asset: GltfAsset, out: Path) -> None:
    """把 .gltf（可含多个外部 buffer/图像）合并写为单个 GLB。

    多个 buffer 串联为一个 BIN chunk，bufferView 的 buffer 索引重映射为 0
    并累加偏移；文件 URI 图像内嵌为 data URI。
    """
    doc = json.loads(json.dumps(asset.doc))  # 深拷贝
    # 串联所有 buffer
    parts: list[bytes] = []
    offsets: list[int] = []
    cursor = 0
    for i in range(len(doc.get("buffers", []))):
        data = asset.buffers[i] if i < len(asset.buffers) else b""
        offsets.append(cursor)
        parts.append(_pad(data, b"\x00"))
        cursor += len(parts[-1])
    bin_data = b"".join(parts)

    # 重映射 bufferView
    for bv in doc.get("bufferViews", []):
        b = bv.get("buffer", 0)
        bv["buffer"] = 0
        bv["byteOffset"] = bv.get("byteOffset", 0) + (
            offsets[b] if b < len(offsets) else 0
        )
    # buffer[0] 去 uri，长度改为合并后总长
    for i, buf in enumerate(doc.get("buffers", [])):
        buf.pop("uri", None)
        buf["byteLength"] = (
            offsets[i + 1] - offsets[i] if i + 1 < len(offsets) else cursor - offsets[i]
        )
    if doc.get("buffers"):
        doc["buffers"][0]["byteLength"] = len(bin_data)
    # 图像内嵌
    base = asset.base_dir or Path(".")
    for img in doc.get("images", []):
        uri = img.get("uri")
        if uri and not uri.startswith("data:"):
            ref = base / uri.split("#", 1)[0]
            mime = img.get("mimeType") or IMAGE_MIME_EXTENSIONS.get(
                ref.suffix, "image/png"
            )
            img["mimeType"] = mime
            img["uri"] = (
                f"data:{mime};base64," + base64.b64encode(ref.read_bytes()).decode()
            )
    write_glb(doc, bin_data, out)


def _glb_to_gltf(asset: GltfAsset, out: Path) -> None:
    """把 GLB 拆写为 .gltf + 外部 .bin + 图像文件。"""
    doc = json.loads(json.dumps(asset.doc))
    stem = out.with_suffix("")
    bin_path = stem.with_suffix(".bin")
    bin_data = asset.buffers[0] if asset.buffers else b""
    bin_path.write_bytes(bin_data)
    for buf in doc.get("buffers", []):
        buf["uri"] = bin_path.name
    # 导出内嵌图像为文件
    base = out.parent
    for i, img in enumerate(doc.get("images", [])):
        uri = img.get("uri", "")
        if uri.startswith("data:"):
            ext = IMAGE_MIME_EXTENSIONS.get(img.get("mimeType", ""), "png")
            img_file = stem.parent / f"{stem.name}_image{i}.{ext}"
            img_file.write_bytes(_decode_data_uri(uri))
            img["uri"] = img_file.name
        elif uri and asset.base_dir:
            # 外部图像复制到输出目录
            src = asset.base_dir / uri.split("#", 1)[0]
            dst = base / src.name
            if src.exists() and src.resolve() != dst.resolve():
                dst.write_bytes(src.read_bytes())
            img["uri"] = dst.name
    stem.with_suffix(".gltf").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"已生成: {stem.with_suffix('.gltf')}")
    if bin_data:
        print(f"已生成: {bin_path.name}")


def cmd_convert(src: Path, dst: Path) -> int:
    """按输入/输出扩展名执行 .gltf <-> .glb 转换。"""
    asset = read_asset(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    src_is_glb = asset.is_glb or src.suffix.lower() == ".glb"
    dst_is_glb = dst.suffix.lower() == ".glb"
    if src_is_glb == dst_is_glb:
        print(
            f"错误: 源与目标形态相同（{'GLB' if src_is_glb else 'glTF'} -> "
            f"{'GLB' if dst_is_glb else 'glTF'}），无可转换",
            file=sys.stderr,
        )
        return 2
    if dst_is_glb:
        _gltf_to_glb(asset, dst)
    else:
        _glb_to_gltf(asset, dst)
    print(f"转换完成: {src} -> {dst}")
    return 0


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def _cmd_inspect(args: argparse.Namespace) -> int:
    asset = read_asset(Path(args.file))
    print(inspect_asset(asset))
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    asset = read_asset(Path(args.file))
    errors, warnings = validate_asset(asset)
    for w in warnings:
        print(f"[警告] {w}")
    for e in errors:
        print(f"[错误] {e}")
    if errors:
        print(f"校验失败: {len(errors)} 个错误, {len(warnings)} 个警告")
        return 1
    print(f"校验通过（{len(warnings)} 个警告）" if warnings else "校验通过")
    return 0


def _cmd_dump(args: argparse.Namespace) -> int:
    asset = read_asset(Path(args.file))
    print(json.dumps(asset.doc, ensure_ascii=False, indent=args.indent))
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI 入口：解析子命令并分发。"""
    parser = argparse.ArgumentParser(
        prog="gltf_tool", description="glTF 2.0 读写工具（.gltf / .glb）"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("inspect", help="读取并打印资产概要")
    p.add_argument("file", help=".gltf 或 .glb 文件")
    p.set_defaults(func=_cmd_inspect)

    p = sub.add_parser("validate", help="结构校验")
    p.add_argument("file")
    p.set_defaults(func=_cmd_validate)

    p = sub.add_parser("convert", help=".gltf <-> .glb 互转")
    p.add_argument("src")
    p.add_argument("dst")
    p.set_defaults(func=lambda a: cmd_convert(Path(a.src), Path(a.dst)))

    p = sub.add_parser("create", help="生成示例立方体（.gltf + .glb）")
    p.add_argument("prefix", help="输出文件前缀，如 out/cube")
    p.set_defaults(func=lambda a: cmd_create(Path(a.prefix)))

    p = sub.add_parser("dump", help="打印 glTF JSON")
    p.add_argument("file")
    p.add_argument("--indent", type=int, default=2)
    p.set_defaults(func=_cmd_dump)

    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, json.JSONDecodeError, KeyError, struct.error) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
