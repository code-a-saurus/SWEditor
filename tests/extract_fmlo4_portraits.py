#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Sentinel Worlds I: Future Magic save/editor tooling
# Copyright (C) 2026
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

"""Extract FMLO4.P80 portrait images into standard BMP files.

This script decodes the FMLO4.P80 image bank used by Sentinel Worlds I.
It writes each image as an 80x80, 8-bit paletted BMP plus a simple
`index.html` gallery for quick browsing.
"""

from __future__ import annotations

import argparse
import csv
import struct
from pathlib import Path

CHUNK_WINDOW = 0x0C80  # 3200 bytes
PLANE_SIZE = 0x0320  # 800 bytes (80 * 10 bytes/row)
WIDTH = 80
HEIGHT = 80
OFFSET_TABLE_ENTRIES = 256

# Standard IBM EGA 16-color palette (RGB, 0-255 range).
EGA_16 = [
    (0, 0, 0),
    (0, 0, 170),
    (0, 170, 0),
    (0, 170, 170),
    (170, 0, 0),
    (170, 0, 170),
    (170, 85, 0),
    (170, 170, 170),
    (85, 85, 85),
    (85, 85, 255),
    (85, 255, 85),
    (85, 255, 255),
    (255, 85, 85),
    (255, 85, 255),
    (255, 255, 85),
    (255, 255, 255),
]


def parse_offset_table(data: bytes) -> list[int]:
    """Read the 256-entry dword offset table at file start."""
    offsets = [struct.unpack_from("<I", data, i * 4)[0] for i in range(OFFSET_TABLE_ENTRIES)]
    monotonic: list[int] = []
    previous = -1

    for value in offsets:
        if value > len(data) or value < previous:
            break
        monotonic.append(value)
        previous = value

    return monotonic


def _advance_dest_offset(offset: int) -> tuple[int, bool]:
    """Mirror the game's destination write traversal order."""
    offset += 0x0A
    done = False
    if offset >= CHUNK_WINDOW:
        offset -= 0x0C7F
        if offset == 0x0A:
            done = True
    return offset, done


def decode_compressed_chunk(data: bytes, start_offset: int) -> bytes:
    """Decode one compressed FMLO4 chunk into 3200 bytes of planar image data."""
    src = bytearray(data[start_offset : start_offset + CHUNK_WINDOW])
    if len(src) < CHUNK_WINDOW:
        src.extend(b"\x00" * (CHUNK_WINDOW - len(src)))

    out = bytearray(CHUNK_WINDOW)
    src_pos = 0
    dst_pos = 0

    while True:
        if src_pos >= len(src):
            raise ValueError("Compressed stream ended before output completed.")

        token = src[src_pos]
        src_pos += 1

        if token in (0xEA, 0xEB, 0xEC):
            if src_pos >= len(src):
                raise ValueError("Missing run-length byte after control token.")

            count = src[src_pos]
            src_pos += 1

            if count == 0xFF:
                run_value = token
                run_count = 1
            else:
                if token == 0xEA:
                    if src_pos >= len(src):
                        raise ValueError("Missing run value after 0xEA token.")
                    run_value = src[src_pos]
                    src_pos += 1
                elif token == 0xEB:
                    run_value = 0x00
                else:
                    run_value = 0xFF
                run_count = count + 1
        else:
            run_value = token
            run_count = 1

        for _ in range(run_count):
            out[dst_pos] = run_value
            dst_pos, finished = _advance_dest_offset(dst_pos)
            if finished:
                return bytes(out)


def planar_to_indexed_pixels(planar: bytes) -> bytes:
    """Convert 4-plane 80x80 EGA data into 1-byte-per-pixel palette indices."""
    pixels = bytearray()

    for y in range(HEIGHT):
        row_base = y * 10
        for byte_x in range(10):
            p0 = planar[row_base + byte_x]
            p1 = planar[PLANE_SIZE + row_base + byte_x]
            p2 = planar[(PLANE_SIZE * 2) + row_base + byte_x]
            p3 = planar[(PLANE_SIZE * 3) + row_base + byte_x]

            for bit in range(7, -1, -1):
                color = (
                    ((p0 >> bit) & 0x01)
                    | (((p1 >> bit) & 0x01) << 1)
                    | (((p2 >> bit) & 0x01) << 2)
                    | (((p3 >> bit) & 0x01) << 3)
                )
                pixels.append(color)

    return bytes(pixels)


def write_indexed_bmp(output_path: Path, pixels: bytes) -> None:
    """Write 80x80 indexed pixels to an 8-bit paletted BMP file."""
    row_stride = ((WIDTH + 3) // 4) * 4
    pixel_data = bytearray()

    for y in range(HEIGHT - 1, -1, -1):  # BMP stores rows bottom-up
        row = bytearray(pixels[y * WIDTH : (y + 1) * WIDTH])
        if row_stride > WIDTH:
            row.extend(b"\x00" * (row_stride - WIDTH))
        pixel_data.extend(row)

    palette = bytearray()
    for i in range(256):
        if i < 16:
            r, g, b = EGA_16[i]
        else:
            r = g = b = 0
        palette.extend((b, g, r, 0))

    data_offset = 14 + 40 + len(palette)
    file_size = data_offset + len(pixel_data)

    with output_path.open("wb") as f:
        f.write(b"BM")
        f.write(struct.pack("<IHHI", file_size, 0, 0, data_offset))
        f.write(
            struct.pack(
                "<IIIHHIIIIII",
                40,  # BITMAPINFOHEADER size
                WIDTH,
                HEIGHT,
                1,  # planes
                8,  # bpp
                0,  # BI_RGB
                len(pixel_data),
                2835,  # X ppm
                2835,  # Y ppm
                256,  # palette entries
                16,  # important colors
            )
        )
        f.write(palette)
        f.write(pixel_data)


def write_html_gallery(output_dir: Path, image_rows: list[dict[str, int]]) -> None:
    """Write a simple local gallery page for quick manual review."""
    lines = [
        "<!doctype html>",
        "<html><head><meta charset='utf-8'><title>FMLO4 Portrait Extract</title>",
        "<style>",
        "body{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:20px}",
        "h1{font-size:20px}",
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:14px}",
        ".card{background:#1b1b1b;border:1px solid #333;padding:10px;border-radius:8px}",
        "img{image-rendering:pixelated;width:120px;height:120px;border:1px solid #444;background:#000}",
        "code{color:#9ad}",
        "</style></head><body>",
        "<h1>FMLO4 Portrait Extract</h1>",
        "<p>Source: <code>FMLO4.P80</code></p>",
        "<div class='grid'>",
    ]

    for row in image_rows:
        image_name = f"portrait_{row['index']:03d}.bmp"
        lines.extend(
            [
                "<div class='card'>",
                f"<img src='{image_name}' alt='{image_name}' />",
                f"<div><code>index {row['index']:03d}</code></div>",
                f"<div>offset: {row['offset']}</div>",
                f"<div>est. packed bytes: {row['packed_size']}</div>",
                "</div>",
            ]
        )

    lines.extend(["</div>", "</body></html>"])
    (output_dir / "index.html").write_text("\n".join(lines), encoding="utf-8")


def extract_all(input_file: Path, output_dir: Path, skip_index_zero: bool) -> int:
    data = input_file.read_bytes()
    offsets = parse_offset_table(data)
    output_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, int]] = []

    for index, start in enumerate(offsets):
        if skip_index_zero and index == 0:
            continue

        if index + 1 < len(offsets):
            packed_size = max(0, offsets[index + 1] - start)
        else:
            packed_size = max(0, len(data) - start)

        planar = decode_compressed_chunk(data, start)
        pixels = planar_to_indexed_pixels(planar)

        output_path = output_dir / f"portrait_{index:03d}.bmp"
        write_indexed_bmp(output_path, pixels)

        rows.append(
            {
                "index": index,
                "offset": start,
                "packed_size": packed_size,
            }
        )

    with (output_dir / "index.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["index", "offset", "packed_size"])
        writer.writeheader()
        writer.writerows(rows)

    write_html_gallery(output_dir, rows)
    return len(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract FMLO4.P80 portraits to viewable BMP files."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("test_data/sentinel_worlds_original_game/FMDAT/FMLO4.P80"),
        help="Path to FMLO4.P80",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("test_data/extracted_fmlo4_portraits"),
        help="Directory for extracted BMP files and gallery metadata.",
    )
    parser.add_argument(
        "--include-index-zero",
        action="store_true",
        help="Include table entry 0 (usually a duplicate/placeholder image).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    count = extract_all(
        input_file=args.input,
        output_dir=args.output_dir,
        skip_index_zero=not args.include_index_zero,
    )
    print(f"Extracted {count} portraits to: {args.output_dir}")
    print(f"Open gallery: {args.output_dir / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
