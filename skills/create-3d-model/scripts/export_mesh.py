#!/usr/bin/env python3
"""glTF/glb -> OBJ(+MTL) / FBX(ASCII 7.4) 导出工具（纯标准库）。

从 glTF 2.0 资产读取所有 primitive 的 POSITION/TEXCOORD_0/索引/材质，
合并导出为：
- OBJ：v/vt/vn/f + 配套 MTL（含 baseColorTexture 的 map_Kd 引用，
  贴图从资产 buffer 中提取为独立 PNG 放在 OBJ 同目录）；
- FBX：ASCII FBX 7.4（FBXHeaderExtension/GlobalSettings/Definitions/
  Objects(Model+Geometry)/Connections），单 Mesh 合并全部 primitive，
  含逐顶点法线、逐多边形顶点 UV、按多边形材质索引。

用法::

    python3 export_mesh.py models/chibi_girl.glb \
        --obj models/chibi_girl.obj --fbx models/chibi_girl.fbx
"""

from __future__ import annotations

import argparse
import struct
import sys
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
                obj.append(f"vt {u:.6f} {v:.6f}")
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
    ap.add_argument("--fbx", help="输出 .fbx 路径（ASCII FBX 7.4）")
    args = ap.parse_args()
    if not args.obj and not args.fbx:
        print("错误: 至少指定 --obj 或 --fbx 之一", file=sys.stderr)
        return 2

    asset = gt.read_asset(Path(args.file))
    if args.obj:
        export_obj(asset, Path(args.obj))
        print(f"已导出 OBJ: {args.obj}")
    if args.fbx:
        export_fbx(asset, Path(args.fbx))
        print(f"已导出 FBX: {args.fbx}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
