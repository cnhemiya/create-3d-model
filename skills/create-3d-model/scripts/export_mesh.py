#!/usr/bin/env python3
"""glTF/glb -> OBJ(+MTL) / FBX(二进制 7.4) 导出工具（纯标准库）。

从 glTF 2.0 资产读取所有 primitive 的 POSITION/TEXCOORD_0/索引/材质，
合并导出为：
- OBJ：v/vt/vn/f + 配套 MTL（含 baseColorTexture 的 map_Kd 引用，
  贴图从资产 buffer 中提取为独立 PNG 放在 OBJ 同目录）；
- FBX：二进制 FBX 7.4（`--fbx`，Blender 5.x 可导入；记录格式
  [endOffset u32 绝对][numProps u32][propListLen u32][nameLen u8][name][属性/子记录]），
  单 Mesh 合并全部 primitive，含逐顶点法线、逐多边形顶点 UV、
  Material/Texture/Video 节点与贴图相对路径引用；
  `--fbx-ascii` 输出旧版 ASCII 7.4（无材质/贴图节点，Blender 5.x 拒收）。

用法::

    python3 export_mesh.py models/chibi_girl.glb \
        --obj models/chibi_girl.obj --fbx models/chibi_girl.fbx
"""

from __future__ import annotations

import argparse
import struct
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gltf_tool as gt

Vec3 = tuple[float, float, float]


# --------------------------------------------------------------------------
# 资产读取
# --------------------------------------------------------------------------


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


class Prim:
    """单个 primitive 的导出中间数据。"""

    def __init__(
        self,
        name: str,
        verts: list[Vec3],
        indices: list[int],
        uvs: list[tuple[float, float]] | None,
        material_idx: int,
    ) -> None:
        self.name = name
        self.verts = verts
        self.indices = indices
        self.uvs = uvs
        self.material_idx = material_idx


def collect_prims(asset: gt.GltfAsset) -> list[Prim]:
    """收集所有 primitive（顶点/索引/uv/材质索引）。"""
    doc = asset.doc
    out: list[Prim] = []
    for mi, mesh in enumerate(doc.get("meshes", [])):
        for pi, prim in enumerate(mesh.get("primitives", [])):
            pos_idx = prim.get("attributes", {}).get("POSITION")
            if pos_idx is None or "indices" not in prim:
                continue
            verts = list(gt.iter_float_vec3(asset, pos_idx))
            if not verts:
                continue
            indices = _read_indices(asset, prim["indices"])
            uvs = None
            uv_idx = prim.get("attributes", {}).get("TEXCOORD_0")
            if uv_idx is not None:
                uvs = _read_vec2(asset, uv_idx)
            name = mesh.get("name") or f"mesh{mi}"
            out.append(
                Prim(f"{name}_{pi}", verts, indices, uvs, prim.get("material", 0))
            )
    return out


def vertex_normals(verts: list[Vec3], indices: list[int]) -> list[Vec3]:
    """按相邻面法线平均计算逐顶点法线（平滑）。"""
    acc: list[list[float]] = [[0.0, 0.0, 0.0] for _ in verts]
    for k in range(0, len(indices) - 2, 3):
        a, b, c = (verts[indices[k + t]] for t in range(3))
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        n = (
            e1[1] * e2[2] - e1[2] * e2[1],
            e1[2] * e2[0] - e1[0] * e2[2],
            e1[0] * e2[1] - e1[1] * e2[0],
        )
        for vi in (indices[k], indices[k + 1], indices[k + 2]):
            acc[vi][0] += n[0]
            acc[vi][1] += n[1]
            acc[vi][2] += n[2]
    out: list[Vec3] = []
    for v in acc:
        m = (v[0] ** 2 + v[1] ** 2 + v[2] ** 2) ** 0.5 or 1.0
        out.append((v[0] / m, v[1] / m, v[2] / m))
    return out


# --------------------------------------------------------------------------
# OBJ + MTL 导出
# --------------------------------------------------------------------------


def _extract_textures(asset: gt.GltfAsset, out_dir: Path) -> list[str]:
    """把资产内嵌贴图提取到 out_dir，返回文件名列表（与 images 索引对齐）。"""
    names: list[str | None] = []
    for i, img in enumerate(asset.doc.get("images", [])):
        if "bufferView" not in img:
            names.append(None)
            continue
        bv = asset.doc["bufferViews"][img["bufferView"]]
        data = asset.buffers[bv.get("buffer", 0)]
        start = bv.get("byteOffset", 0)
        blob = data[start : start + bv["byteLength"]]
        ext = {"image/png": "png", "image/jpeg": "jpg"}.get(
            img.get("mimeType", ""), "png"
        )
        fname = f"texture_{i}.{ext}"
        (out_dir / fname).write_bytes(blob)
        names.append(fname)
    return names


def export_obj(asset: gt.GltfAsset, out_obj: Path) -> None:
    """导出 OBJ + MTL（贴图提取到同目录）。"""
    out_dir = out_obj.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    tex_names = _extract_textures(asset, out_dir)

    mtl_name = out_obj.stem + ".mtl"
    mtl_lines = ["# generated by export_mesh.py"]
    mat_names: list[str] = []
    for i, mat in enumerate(asset.doc.get("materials", [])):
        mname = f"mat{i}"
        mat_names.append(mname)
        pbr = mat.get("pbrMetallicRoughness", {})
        kd = pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
        mtl_lines.append(f"newmtl {mname}")
        bct = mat.get("baseColorTexture") or (
            mat.get("pbrMetallicRoughness") or {}
        ).get("baseColorTexture")
        if bct is not None:
            tex_idx = bct.get("index", 0)
            tex_file = tex_names[tex_idx] if tex_idx < len(tex_names) else None
            mtl_lines.append("Kd 1 1 1")
            if tex_file:
                mtl_lines.append(f"map_Kd {tex_file}")
        else:
            mtl_lines.append("Kd " + " ".join(f"{c:.4f}" for c in kd[:3]))
        mtl_lines.append("")
    (out_dir / mtl_name).write_text("\n".join(mtl_lines) + "\n", encoding="utf-8")

    obj: list[str] = [
        "# generated by export_mesh.py",
        f"mtllib {mtl_name}",
    ]
    v_off = t_off = n_off = 0
    for prim in collect_prims(asset):
        normals = vertex_normals(prim.verts, prim.indices)
        obj.append(f"g {prim.name}")
        obj.append(
            f"usemtl {mat_names[prim.material_idx] if prim.material_idx < len(mat_names) else mat_names[0]}"
        )
        for v in prim.verts:
            obj.append("v " + " ".join(f"{c:.6f}" for c in v))
        if prim.uvs is not None:
            for u, v in prim.uvs:
                # OBJ 规范 uv 原点在左下（glTF 在左上），导出时翻转 v 对齐
                obj.append(f"vt {u:.6f} {1.0 - v:.6f}")
        for n in normals:
            obj.append("vn " + " ".join(f"{c:.6f}" for c in n))
        has_uv = prim.uvs is not None
        for k in range(0, len(prim.indices) - 2, 3):
            corners = []
            for t in range(3):
                vi = prim.indices[k + t]
                v_i = v_off + vi + 1
                n_i = n_off + vi + 1
                if has_uv:
                    t_i = t_off + vi + 1
                    corners.append(f"{v_i}/{t_i}/{n_i}")
                else:
                    corners.append(f"{v_i}//{n_i}")
            obj.append("f " + " ".join(corners))
        v_off += len(prim.verts)
        t_off += len(prim.uvs) if prim.uvs else 0
        n_off += len(prim.verts)
    out_obj.write_text("\n".join(obj) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# FBX（二进制 7.4）导出
# --------------------------------------------------------------------------


class _FbxNode:
    """二进制 FBX 记录：[endOffset u32 绝对][numProps u32][propListLen u32]
    [nameLen u8][name][属性×numProps][子记录…]；name 不带尾零。
    """

    def __init__(
        self, name: str, props: list[bytes] | None = None, children: list = ()
    ) -> None:
        self.name = name
        self.props = props or []
        self.children = list(children)

    def serialize(self, pos: int) -> bytes:
        name = self.name.encode("utf-8")
        props_b = b"".join(self.props)
        q = pos + 13 + len(name) + len(props_b)
        child_blobs: list[bytes] = []
        for c in self.children:  # 子记录顺序排布，各自 endOffset 才自洽
            blob = c.serialize(q)
            child_blobs.append(blob)
            q += len(blob)
        if not self.props or self.children:
            # 块节点（含子记录的节点，无论有无直接属性）以空 sentinel 收尾
            # （endOffset=0、nameLen=0，占 13 字节），读取器据此判界；
            # 纯叶属性节点不带；对照 Blender 5.0 导出样本
            child_blobs.append(struct.pack("<IIIB", 0, 0, 0, 0))
        children_b = b"".join(child_blobs)
        total = 13 + len(name) + len(props_b) + len(children_b)
        header = struct.pack(
            "<IIIB", pos + total, len(self.props), len(props_b), len(name)
        )
        return header + name + props_b + children_b


def _fbx_i(v: int) -> bytes:
    return b"I" + struct.pack("<i", v)


def _fbx_l(v: int) -> bytes:
    return b"L" + struct.pack("<q", v)


def _fbx_d(v: float) -> bytes:
    return b"D" + struct.pack("<d", v)


def _fbx_c(v: int) -> bytes:
    return b"C" + struct.pack("<B", v & 0xFF)


def _fbx_s(s: str) -> bytes:
    raw = s.encode("utf-8")
    return b"S" + struct.pack("<I", len(raw)) + raw


def _fbx_arr(code: int, fmt: str, values: list[float] | list[int]) -> bytes:
    """数组属性：[type u8][count u32][compression u32=0][length u32][data]。"""
    raw = struct.pack("<" + fmt * len(values), *values)
    return struct.pack("<BIII", code, len(values), 0, len(raw)) + raw


def _fbx_p(
    name: str, ptype: str, values: list, subtype: str = "", flag: str = ""
) -> _FbxNode:
    """Properties70 子记录 P：[S 名][S 类型][S 子类][S 标志][值…]。"""
    props = [_fbx_s(name), _fbx_s(ptype), _fbx_s(subtype), _fbx_s(flag)]
    for v in values:
        if isinstance(v, str):
            props.append(_fbx_s(v))
        elif isinstance(v, float):
            props.append(_fbx_d(v))
        else:
            props.append(_fbx_i(int(v)))
    return _FbxNode("P", props)


def export_fbx_binary(asset: gt.GltfAsset, out_fbx: Path) -> None:
    """导出单 Mesh 合并的二进制 FBX 7.4（含材质/贴图/Video 节点）。"""
    out_fbx.parent.mkdir(parents=True, exist_ok=True)
    prims = collect_prims(asset)
    if not prims:
        raise ValueError("资产中没有可导出的 primitive")

    verts: list[float] = []
    norms: list[float] = []
    uvs: list[float] = []
    poly_idx: list[int] = []
    mat_per_poly: list[int] = []
    norm_idx: list[int] = []
    uv_idx: list[int] = []
    v_off = 0

    # glTF Y-up -> FBX Z-up（UpAxis=2 如实声明）：(x, y, z) -> (x, -z, y)
    def to_z_up(v: Vec3) -> Vec3:
        return (v[0], -v[2], v[1])

    for prim in prims:
        normals = vertex_normals(prim.verts, prim.indices)
        for v in prim.verts:
            verts += list(to_z_up(v))
        for n in normals:
            norms += list(to_z_up(n))
        for k in range(0, len(prim.indices) - 2, 3):
            tri = [prim.indices[k + t] for t in range(3)]
            for t in range(3):
                vi = tri[t]
                if prim.uvs is not None:
                    # FBX 导入器不翻转 v（glTF 导入器会）：写 1-v 对齐
                    uvs += [prim.uvs[vi][0], 1.0 - prim.uvs[vi][1]]
                else:
                    uvs += [0.0, 0.0]
                uv_idx.append(len(uv_idx))
                norm_idx.append(v_off + vi)
                mat_per_poly.append(prim.material_idx)
            # FBX 多边形索引用补码标记最后一个顶点
            poly_idx += [v_off + tri[0], v_off + tri[1], ~(v_off + tri[2])]
        v_off += len(prim.verts)

    doc = asset.doc
    meshes = doc.get("meshes", [])
    mesh_name = (meshes[0].get("name") if meshes else None) or "Mesh"
    mats = doc.get("materials", [])
    tex_names = _extract_textures(asset, out_fbx.parent)

    def mat_name(i: int) -> str:
        return (mats[i].get("name") if i < len(mats) else None) or f"mat{i}"

    def video_name(tex_idx: int) -> str:
        imgs = doc.get("images", [])
        return (
            imgs[tex_idx].get("name") if tex_idx < len(imgs) else None
        ) or f"image{tex_idx}"

    MODEL_ID, GEOM_ID = 100, 200
    mat_ids = [300 + i for i in range(len(mats))]
    tex_ids: list[int] = []
    vid_ids: list[int] = []
    for i, mat in enumerate(mats):
        pbr = mat.get("pbrMetallicRoughness", {})
        bct = mat.get("baseColorTexture") or pbr.get("baseColorTexture")
        tex_ids.append(400 + i if bct is not None else 0)
        vid_ids.append(500 + i if bct is not None else 0)

    if len(mats) <= 1:
        mat_layer = _FbxNode(
            "LayerElementMaterial",
            [_fbx_i(0)],
            [
                _FbxNode("Version", [_fbx_i(101)]),
                _FbxNode("Name", [_fbx_s("")]),
                _FbxNode("MappingInformationType", [_fbx_s("AllSame")]),
                _FbxNode("ReferenceInformationType", [_fbx_s("IndexToDirect")]),
                _FbxNode("Materials", [_fbx_arr(ord("i"), "i", [0])]),
            ],
        )
    else:
        mat_layer = _FbxNode(
            "LayerElementMaterial",
            [_fbx_i(0)],
            [
                _FbxNode("Version", [_fbx_i(101)]),
                _FbxNode("Name", [_fbx_s("")]),
                _FbxNode("MappingInformationType", [_fbx_s("ByPolygon")]),
                _FbxNode("ReferenceInformationType", [_fbx_s("IndexToDirect")]),
                _FbxNode("Materials", [_fbx_arr(ord("i"), "i", mat_per_poly)]),
            ],
        )

    geo = _FbxNode(
        "Geometry",
        [_fbx_l(GEOM_ID), _fbx_s(f"{mesh_name}\x00\x01Geometry"), _fbx_s("Mesh")],
        [
            _FbxNode("Properties70"),
            _FbxNode("GeometryVersion", [_fbx_i(124)]),
            _FbxNode("Vertices", [_fbx_arr(ord("d"), "d", verts)]),
            _FbxNode("PolygonVertexIndex", [_fbx_arr(ord("i"), "i", poly_idx)]),
            _FbxNode(
                "LayerElementNormal",
                [_fbx_i(0)],
                [
                    _FbxNode("Version", [_fbx_i(101)]),
                    _FbxNode("Name", [_fbx_s("")]),
                    _FbxNode("MappingInformationType", [_fbx_s("ByPolygonVertex")]),
                    _FbxNode("ReferenceInformationType", [_fbx_s("IndexToDirect")]),
                    _FbxNode("Normals", [_fbx_arr(ord("d"), "d", norms)]),
                    _FbxNode("NormalsIndex", [_fbx_arr(ord("i"), "i", norm_idx)]),
                ],
            ),
            _FbxNode(
                "LayerElementUV",
                [_fbx_i(0)],
                [
                    _FbxNode("Version", [_fbx_i(101)]),
                    _FbxNode("Name", [_fbx_s("UVMap")]),
                    _FbxNode("MappingInformationType", [_fbx_s("ByPolygonVertex")]),
                    _FbxNode("ReferenceInformationType", [_fbx_s("IndexToDirect")]),
                    _FbxNode("UV", [_fbx_arr(ord("d"), "d", uvs)]),
                    _FbxNode("UVIndex", [_fbx_arr(ord("i"), "i", uv_idx)]),
                ],
            ),
            mat_layer,
            _FbxNode(
                "Layer",
                [_fbx_i(0)],
                [
                    _FbxNode(
                        "LayerElement",
                        [],
                        [
                            _FbxNode("Type", [_fbx_s("LayerElementNormal")]),
                            _FbxNode("TypedIndex", [_fbx_i(0)]),
                        ],
                    ),
                    _FbxNode(
                        "LayerElement",
                        [],
                        [
                            _FbxNode("Type", [_fbx_s("LayerElementUV")]),
                            _FbxNode("TypedIndex", [_fbx_i(0)]),
                        ],
                    ),
                    _FbxNode(
                        "LayerElement",
                        [],
                        [
                            _FbxNode("Type", [_fbx_s("LayerElementMaterial")]),
                            _FbxNode("TypedIndex", [_fbx_i(0)]),
                        ],
                    ),
                ],
            ),
        ],
    )
    model = _FbxNode(
        "Model",
        [_fbx_l(MODEL_ID), _fbx_s(f"{mesh_name}\x00\x01Model"), _fbx_s("Mesh")],
        [
            _FbxNode("Version", [_fbx_i(232)]),
            _FbxNode(
                "Properties70",
                [],
                [
                    _fbx_p("Lcl Rotation", "Lcl Rotation", [0.0, 0.0, 0.0], "", "A"),
                    _fbx_p(
                        "Lcl Scaling", "Lcl Scaling", [100.0, 100.0, 100.0], "", "A"
                    ),
                    _fbx_p("DefaultAttributeIndex", "int", [0], "Integer", ""),
                    _fbx_p("InheritType", "enum", [1], "", ""),
                ],
            ),
            _FbxNode("MultiLayer", [_fbx_i(0)]),
            _FbxNode("MultiTake", [_fbx_i(0)]),
            _FbxNode("Shading", [_fbx_c(1)]),
            _FbxNode("Culling", [_fbx_s("CullingOff")]),
        ],
    )

    obj_children = [geo, model]
    conn_children = [
        _FbxNode("C", [_fbx_s("OO"), _fbx_l(MODEL_ID), _fbx_l(0)]),
        _FbxNode("C", [_fbx_s("OO"), _fbx_l(GEOM_ID), _fbx_l(MODEL_ID)]),
    ]
    for i, mat in enumerate(mats):
        pbr = mat.get("pbrMetallicRoughness", {})
        kd = pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
        obj_children.append(
            _FbxNode(
                "Material",
                [
                    _fbx_l(mat_ids[i]),
                    _fbx_s(f"{mat_name(i)}\x00\x01Material"),
                    _fbx_s(""),
                ],
                [
                    _FbxNode("Version", [_fbx_i(102)]),
                    _FbxNode("ShadingModel", [_fbx_s("Phong")]),
                    _FbxNode("MultiLayer", [_fbx_i(0)]),
                    _FbxNode(
                        "Properties70",
                        [],
                        [_fbx_p("DiffuseColor", "Color", list(kd[:3]), "", "A")],
                    ),
                ],
            )
        )
        conn_children.append(
            _FbxNode("C", [_fbx_s("OO"), _fbx_l(mat_ids[i]), _fbx_l(MODEL_ID)])
        )
        bct = mat.get("baseColorTexture") or pbr.get("baseColorTexture")
        if bct is None or not tex_ids[i]:
            continue
        tex_idx = bct.get("index", 0)
        rel = tex_names[tex_idx] if tex_idx < len(tex_names) else None
        if rel is None:
            continue
        abs_path = str((out_fbx.parent / rel).resolve())
        vname = video_name(tex_idx)
        tname = f"base_color_texture_{i}"
        obj_children.append(
            _FbxNode(
                "Texture",
                [_fbx_l(tex_ids[i]), _fbx_s(f"{tname}\x00\x01Texture"), _fbx_s("")],
                [
                    _FbxNode("Type", [_fbx_s("TextureVideoClip")]),
                    _FbxNode("Version", [_fbx_i(202)]),
                    _FbxNode("TextureName", [_fbx_s(f"{tname}\x00\x01Texture")]),
                    _FbxNode("Media", [_fbx_s(f"{vname}\x00\x01Video")]),
                    _FbxNode("FileName", [_fbx_s(abs_path)]),
                    _FbxNode("RelativeFilename", [_fbx_s(rel)]),
                    _FbxNode(
                        "Properties70",
                        [],
                        [
                            _fbx_p("PremultiplyAlpha", "bool", [0], "", ""),
                            _fbx_p("WrapModeU", "enum", [1], "", ""),
                            _fbx_p("WrapModeV", "enum", [1], "", ""),
                            _fbx_p("UseMaterial", "bool", [1], "", ""),
                        ],
                    ),
                ],
            )
        )
        obj_children.append(
            _FbxNode(
                "Video",
                [_fbx_l(vid_ids[i]), _fbx_s(f"{vname}\x00\x01Video"), _fbx_s("Clip")],
                [
                    _FbxNode("Type", [_fbx_s("Clip")]),
                    _FbxNode(
                        "Properties70",
                        [],
                        [_fbx_p("Path", "KString", [abs_path], "Url", "")],
                    ),
                    _FbxNode("UseMipMap", [_fbx_i(0)]),
                    _FbxNode("Filename", [_fbx_s(abs_path)]),
                    _FbxNode("RelativeFilename", [_fbx_s(rel)]),
                ],
            )
        )
        conn_children.append(
            _FbxNode(
                "C",
                [
                    _fbx_s("OP"),
                    _fbx_l(tex_ids[i]),
                    _fbx_l(mat_ids[i]),
                    _fbx_s("DiffuseColor"),
                ],
            )
        )
        conn_children.append(
            _FbxNode("C", [_fbx_s("OO"), _fbx_l(vid_ids[i]), _fbx_l(tex_ids[i])])
        )

    roots = [
        _FbxNode(
            "FBXHeaderExtension",
            [],
            [
                _FbxNode("FBXHeaderVersion", [_fbx_i(1003)]),
                _FbxNode("FBXVersion", [_fbx_i(7400)]),
                _FbxNode("Creator", [_fbx_s("export_mesh.py (gltf->fbx) binary")]),
            ],
        ),
        _FbxNode(
            "GlobalSettings",
            [],
            [
                _FbxNode("Version", [_fbx_i(1000)]),
                _FbxNode(
                    "Properties70",
                    [],
                    [
                        _fbx_p("UpAxis", "int", [2], "Integer", ""),
                        _fbx_p("UpAxisSign", "int", [1], "Integer", ""),
                        _fbx_p("FrontAxis", "int", [4], "Integer", ""),
                        _fbx_p("FrontAxisSign", "int", [1], "Integer", ""),
                        _fbx_p("CoordAxis", "int", [0], "Integer", ""),
                        _fbx_p("CoordAxisSign", "int", [1], "Integer", ""),
                    ],
                ),
            ],
        ),
        _FbxNode("Objects", [], obj_children),
        _FbxNode("Connections", [], conn_children),
        _FbxNode("Takes", [], [_FbxNode("Current", [_fbx_s("")])]),
    ]
    body = bytearray()
    pos = 27
    for root in roots:
        blob = root.serialize(pos)
        body += blob
        pos += len(blob)
    # 文件尾 trailer（对照 Blender 5.0 导出样本）：12 零 + GUID + 14 零 +
    # 版本号 + 120 零 + GUID；读取器以此校验文件收尾
    trailer = (
        b"\x00" * 12
        + uuid.uuid4().bytes
        + b"\x00" * 14
        + struct.pack("<I", 7400)
        + b"\x00" * 120
        + uuid.uuid4().bytes
    )
    header = b"Kaydara FBX Binary  \x00\x1a\x00" + struct.pack("<I", 7400)
    out_fbx.write_bytes(header + bytes(body) + trailer)


# --------------------------------------------------------------------------
# FBX（ASCII 7.4）导出
# --------------------------------------------------------------------------


def _fmt(values: list[float]) -> str:
    """浮点列表格式化为 FBX 逗号分隔串。"""
    return ",".join(f"{v:.6f}" for v in values)


def export_fbx(asset: gt.GltfAsset, out_fbx: Path) -> None:
    """导出单 Mesh 合并的 ASCII FBX 7.4。"""
    out_fbx.parent.mkdir(parents=True, exist_ok=True)
    prims = collect_prims(asset)
    if not prims:
        raise ValueError("资产中没有可导出的 primitive")

    verts: list[float] = []
    norms: list[float] = []
    uvs: list[float] = []
    poly_idx: list[int] = []
    mat_idx: list[int] = []
    v_off = 0
    for prim in prims:
        normals = vertex_normals(prim.verts, prim.indices)
        for v in prim.verts:
            verts += [v[0], v[1], v[2]]
        for n in normals:
            norms += [n[0], n[1], n[2]]
        for k in range(0, len(prim.indices) - 2, 3):
            tri = [prim.indices[k + t] for t in range(3)]
            for t in range(3):
                vi = tri[t]
                if prim.uvs is not None:
                    uvs += [prim.uvs[vi][0], prim.uvs[vi][1]]
                else:
                    uvs += [0.0, 0.0]
            # FBX 多边形索引用补码标记最后一个顶点
            poly_idx += [v_off + tri[0], v_off + tri[1], ~(v_off + tri[2])]
            mat_idx += [prim.material_idx] * 3
        v_off += len(prim.verts)

    n_mat = max(1, len(asset.doc.get("materials", [])))
    lines = [
        "; FBX 7.4.0 project file",
        "FBX 7.4.0 project file",
        "FBXHeaderExtension:  {",
        "\tFBXHeaderVersion: 1003",
        "\tFBXVersion: 7400",
        "\tCreationTimeStamp: 1000",
        '\tCreator: "export_mesh.py (gltf->fbx)"',
        "}",
        "GlobalSettings:  {",
        "\tVersion: 1000",
        "\tProperties70:  {",
        "\t\tUpAxis: 2",
        "\t\tUpAxisSign: 1",
        "\t\tFrontAxis: 4",
        "\t\tFrontAxisSign: 1",
        "\t\tCoordAxis: 0",
        "\t\tCoordAxisSign: 1",
        "\t}",
        "}",
        "Definitions:  {",
        "\tVersion: 117",
        "\tCount: 2",
        '\tObjectType: "Model" {',
        "\t\tCount: 1",
        "\t}",
        '\tObjectType: "Geometry" {',
        "\t\tCount: 1",
        "\t}",
        "}",
        "Objects:  {",
        '\tModel: 100, "Model::Mesh", "Mesh" {',
        "\t\tVersion: 232",
        "\t\tProperties70:  {",
        "\t\t}",
        "\t\tShading: T",
        '\t\tCulling: "CullingOff"',
        "\t}",
        '\tGeometry: 200, "Geometry::Mesh", "Mesh" {',
        "\t\tVersion: 132",
        f"\t\tVertices: {_fmt(verts)}",
        f"\t\tPolygonVertexIndex: {','.join(str(i) for i in poly_idx)}",
        "\t\tGeometryVersion: 124",
        "\t\tLayerElementNormal: 0 {",
        "\t\t\tVersion: 101",
        '\t\t\tName: ""',
        '\t\t\tMappingInformationType: "ByVertice"',
        '\t\t\tReferenceInformationType: "Direct"',
        f"\t\t\tNormals: {_fmt(norms)}",
        "\t\t}",
        "\t\tLayerElementUV: 0 {",
        "\t\t\tVersion: 101",
        '\t\t\tName: "UVMap"',
        '\t\t\tMappingInformationType: "ByPolygonVertex"',
        '\t\t\tReferenceInformationType: "Direct"',
        f"\t\t\tUV: {_fmt(uvs)}",
        "\t\t}",
        "\t\tLayerElementMaterial: 0 {",
        "\t\t\tVersion: 101",
        '\t\t\tName: ""',
        '\t\t\tMappingInformationType: "ByPolygon"',
        '\t\t\tReferenceInformationType: "IndexToDirect"',
        f"\t\t\tMaterials: {','.join(str(i) for i in mat_idx)}",
        f"\t\t\tMaterialsCount: {n_mat}",
        "\t\t}",
        "\t\tLayer: 0 {",
        "\t\t\tVersion: 100",
        "\t\t}",
        "\t}",
        "}",
        "Connections:  {",
        '\tC: "OO",200,100',
        '\tC: "OO",100,0',
        "}",
    ]
    out_fbx.write_text("\n".join(lines) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def main() -> int:
    """解析参数并导出 OBJ/FBX。"""
    ap = argparse.ArgumentParser(description="glTF/glb -> OBJ/FBX 导出")
    ap.add_argument("file", help="输入 .gltf/.glb")
    ap.add_argument("--obj", help="输出 .obj 路径（同时写 .mtl 与贴图）")
    ap.add_argument(
        "--fbx", help="输出 .fbx 路径（二进制 FBX 7.4，Blender 5.x 可导入）"
    )
    ap.add_argument(
        "--fbx-ascii", help="输出 .fbx 路径（旧版 ASCII FBX 7.4，无材质/贴图）"
    )
    args = ap.parse_args()
    if not args.obj and not args.fbx and not args.fbx_ascii:
        print("错误: 至少指定 --obj / --fbx / --fbx-ascii 之一", file=sys.stderr)
        return 2

    asset = gt.read_asset(Path(args.file))
    if args.obj:
        export_obj(asset, Path(args.obj))
        print(f"已导出 OBJ: {args.obj}")
    if args.fbx:
        export_fbx_binary(asset, Path(args.fbx))
        print(f"已导出 FBX(二进制): {args.fbx}")
    if args.fbx_ascii:
        export_fbx(asset, Path(args.fbx_ascii))
        print(f"已导出 FBX(ASCII): {args.fbx_ascii}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
