#!/usr/bin/env python3
"""PNG 读写工具（纯标准库）：8-bit RGB、非隔行。

- encode_png / write_png：filter 0 编码（zlib 压缩）；
- decode_png：解析 IHDR/IDAT、zlib 解压并执行 scanline 反滤波
  （支持 filter 0-4），返回宽、高与按行主序存放的 RGB 字节。
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path


def _chunk(tag: bytes, data: bytes) -> bytes:
    """构造 PNG chunk（长度 + tag + 数据 + CRC）。"""
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def encode_png(rows: list[list[tuple[int, int, int]]]) -> bytes:
    """把像素行数组编码为 PNG 字节（8-bit RGB，filter 0）。"""
    height = len(rows)
    width = len(rows[0]) if rows else 0
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for r, g, b in row:
            raw += bytes((r, g, b))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )


def write_png(path: Path, rows: list[list[tuple[int, int, int]]]) -> None:
    """写 PNG 文件。"""
    path.write_bytes(encode_png(rows))


def _paeth(a: int, b: int, c: int) -> int:
    """PNG filter 4 的 Paeth 预测器。"""
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def decode_png(data: bytes) -> tuple[int, int, bytearray]:
    """解码 8-bit RGB 非隔行 PNG。

    Args:
        data: PNG 文件完整字节。

    Returns:
        (宽, 高, 行主序 RGB 字节)。

    Raises:
        ValueError: 签名、颜色类型或数据不合法。
    """
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("不是 PNG 文件")
    pos = 8
    width = height = 0
    idat = bytearray()
    while pos < len(data):
        (length,) = struct.unpack_from(">I", data, pos)
        tag = data[pos + 4 : pos + 8]
        payload = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, color_type, _, _, interlace = struct.unpack(
                ">IIBB BBB", payload[:13]
            )
            if depth != 8 or color_type != 2 or interlace != 0:
                raise ValueError(
                    f"仅支持 8-bit RGB 非隔行 PNG，实际 depth={depth} "
                    f"color={color_type} interlace={interlace}"
                )
        elif tag == b"IDAT":
            idat += payload
        elif tag == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    stride = width * 3
    out = bytearray(width * height * 3)
    prev = bytearray(stride)
    src = 0
    for y in range(height):
        filter_type = raw[src]
        src += 1
        line = bytearray(raw[src : src + stride])
        src += stride
        if filter_type == 1:  # Sub
            for x in range(3, stride):
                line[x] = (line[x] + line[x - 3]) & 0xFF
        elif filter_type == 2:  # Up
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 0xFF
        elif filter_type == 3:  # Average
            for x in range(stride):
                left = line[x - 3] if x >= 3 else 0
                line[x] = (line[x] + (left + prev[x]) // 2) & 0xFF
        elif filter_type == 4:  # Paeth
            for x in range(stride):
                left = line[x - 3] if x >= 3 else 0
                upleft = prev[x - 3] if x >= 3 else 0
                line[x] = (line[x] + _paeth(left, prev[x], upleft)) & 0xFF
        elif filter_type != 0:
            raise ValueError(f"未知 filter 类型 {filter_type}（第 {y} 行）")
        out[y * stride : (y + 1) * stride] = line
        prev = line
    return width, height, out
