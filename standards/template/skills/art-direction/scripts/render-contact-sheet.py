#!/usr/bin/env python3
"""Render Light + Dark multi-size contact sheets or side-by-side strips for SVGs.

Uses 100% Python 3 standard library plus an external SVG rasterizer
(rsvg-convert, resvg, or inkscape). Zero third-party Python dependencies.
"""

from __future__ import annotations

import argparse
import base64
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Sequence
from xml.sax.saxutils import escape as xml_escape

# --- Constants ---

LIGHT_BG = "#f6f5f4"
LIGHT_BORDER = "#d5d3cf"
LIGHT_TEXT = "#242424"

DARK_BG = "#1e1e1e"
DARK_BORDER = "#3a3a3a"
DARK_TEXT = "#e8e8e8"

SHEET_BG = "#808084"
HEADER_TEXT = "#ffffff"
HEADER_HEIGHT = 28
LABEL_HEIGHT = 20
TILE_PAD = 16
GAP = 12
DEFAULT_SIZES = "16,32,64,256"
DEFAULT_STRIP_SIZE = 192
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CONVERTERS = ("rsvg-convert", "resvg", "inkscape")


# --- Helpers ---


def parse_sizes(raw: str) -> list[int]:
    """Parse a comma-separated list of positive pixel sizes."""
    sizes: list[int] = []
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        value = int(token)
        if value <= 0:
            raise ValueError(f"Size must be positive, got {value}")
        sizes.append(value)
    if not sizes:
        raise ValueError("At least one positive size is required")
    return sizes


def parse_png_dimensions(png_bytes: bytes) -> tuple[int, int]:
    """Extract (width, height) from a PNG IHDR chunk without external libraries."""
    if len(png_bytes) < 24 or png_bytes[:8] != PNG_SIGNATURE or png_bytes[12:16] != b"IHDR":
        raise ValueError("Invalid PNG data (missing signature or IHDR chunk)")
    width, height = struct.unpack(">II", png_bytes[16:24])
    return int(width), int(height)


def detect_svg_converter() -> str | None:
    """Return the first available SVG-to-PNG converter on PATH."""
    for candidate in CONVERTERS:
        if shutil.which(candidate) is not None:
            return candidate
    return None


def rasterize_svg(
    svg_path: Path,
    out_path: Path,
    converter: str,
    box_size: int | None = None,
) -> tuple[bytes, int, int]:
    """Rasterize an SVG file to PNG and return (png_bytes, width, height)."""
    if converter == "rsvg-convert":
        cmd = ["rsvg-convert"]
        if box_size is not None:
            cmd.extend(["-w", str(box_size), "-h", str(box_size), "--keep-aspect-ratio"])
        cmd.extend(["-o", str(out_path), str(svg_path)])
    elif converter == "resvg":
        cmd = ["resvg"]
        if box_size is not None:
            cmd.extend(["-w", str(box_size), "-h", str(box_size)])
        cmd.extend([str(svg_path), str(out_path)])
    elif converter == "inkscape":
        cmd = ["inkscape", "--export-type=png", f"--export-filename={out_path}"]
        if box_size is not None:
            cmd.extend(["-w", str(box_size)])
        cmd.append(str(svg_path))
    else:
        raise RuntimeError(f"Unsupported SVG converter: {converter}")

    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0 or not out_path.is_file():
        size_note = f" ({box_size}px)" if box_size is not None else ""
        raise RuntimeError(
            f"{converter} failed for {svg_path}{size_note}: {result.stderr.strip()}"
        )

    png_bytes = out_path.read_bytes()
    width, height = parse_png_dimensions(png_bytes)
    return png_bytes, width, height


def draw_tile_svg(
    x: int,
    y: int,
    sprite_b64: str,
    sprite_w: int,
    sprite_h: int,
    label: str,
    tile_size: int,
    bg: str,
    border: str,
    text_color: str,
) -> tuple[str, int, int]:
    """Build an SVG group for a bordered tile with a centered raster sprite and label."""
    width = tile_size + TILE_PAD * 2
    height = tile_size + TILE_PAD * 2 + LABEL_HEIGHT
    img_x = x + (width - sprite_w) // 2
    img_y = y + TILE_PAD + (tile_size - sprite_h) // 2
    text_x = x + width // 2
    text_y = y + tile_size + TILE_PAD * 2 + 14
    safe_label = xml_escape(label)

    group = (
        f'  <g>\n'
        f'    <rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{bg}"/>\n'
        f'    <rect x="{x + 0.5}" y="{y + 0.5}" width="{width - 1}" height="{height - 1}" '
        f'fill="none" stroke="{border}" stroke-width="1"/>\n'
        f'    <image href="data:image/png;base64,{sprite_b64}" '
        f'xlink:href="data:image/png;base64,{sprite_b64}" '
        f'x="{img_x}" y="{img_y}" width="{sprite_w}" height="{sprite_h}" '
        f'style="image-rendering:pixelated"/>\n'
        f'    <text x="{text_x}" y="{text_y}" text-anchor="middle" '
        f'font-family="sans-serif" font-size="11" fill="{text_color}">{safe_label}</text>\n'
        f'  </g>'
    )
    return group, width, height


def _wrap_canvas_svg(fragments: Sequence[str], canvas_w: int, canvas_h: int) -> str:
    body = "\n".join(fragments)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{canvas_w}" height="{canvas_h}" viewBox="0 0 {canvas_w} {canvas_h}">\n'
        f'  <rect width="{canvas_w}" height="{canvas_h}" fill="{SHEET_BG}"/>\n'
        f"{body}\n"
        f"</svg>\n"
    )


def build_strip_sheet_svg(
    svgs: Sequence[Path],
    strip_size: int,
    work_dir: Path,
    converter: str,
) -> tuple[str, int, int]:
    """Build a composite SVG placing all SVGs side-by-side in Light and Dark rows."""
    sprites: list[tuple[str, str, int, int]] = []
    for idx, svg in enumerate(svgs):
        png_path = work_dir / f"strip-{idx}-{strip_size}.png"
        png_bytes, sw, sh = rasterize_svg(svg, png_path, converter, box_size=strip_size)
        sprites.append((svg.stem, base64.b64encode(png_bytes).decode("ascii"), sw, sh))

    tile_w = strip_size + TILE_PAD * 2
    tile_h = strip_size + TILE_PAD * 2 + LABEL_HEIGHT
    row_w = len(sprites) * tile_w + GAP * (len(sprites) - 1)
    canvas_w = row_w + GAP * 2
    canvas_h = HEADER_HEIGHT * 2 + tile_h * 2 + GAP * 3

    fragments: list[str] = []
    y = GAP
    fragments.append(
        f'  <text x="{GAP}" y="{y + 18}" font-family="sans-serif" font-size="13" '
        f'fill="{HEADER_TEXT}">{xml_escape(f"Light Strip ({strip_size}px)")}</text>'
    )
    y += HEADER_HEIGHT
    x = GAP
    for label, b64, sw, sh in sprites:
        tile_svg, tw, _ = draw_tile_svg(
            x, y, b64, sw, sh, label, strip_size, LIGHT_BG, LIGHT_BORDER, LIGHT_TEXT
        )
        fragments.append(tile_svg)
        x += tw + GAP

    y += tile_h + GAP
    fragments.append(
        f'  <text x="{GAP}" y="{y + 18}" font-family="sans-serif" font-size="13" '
        f'fill="{HEADER_TEXT}">{xml_escape(f"Dark Strip ({strip_size}px)")}</text>'
    )
    y += HEADER_HEIGHT
    x = GAP
    for label, b64, sw, sh in sprites:
        tile_svg, tw, _ = draw_tile_svg(
            x, y, b64, sw, sh, label, strip_size, DARK_BG, DARK_BORDER, DARK_TEXT
        )
        fragments.append(tile_svg)
        x += tw + GAP

    return _wrap_canvas_svg(fragments, canvas_w, canvas_h), canvas_w, canvas_h


def build_contact_sheet_svg(
    svgs: Sequence[Path],
    sizes: Sequence[int],
    work_dir: Path,
    converter: str,
) -> tuple[str, int, int]:
    """Build a composite SVG rendering each SVG at every requested size (Light + Dark)."""
    rows: list[tuple[str, list[tuple[str, str, int, int, int, str, str, str]]]] = []
    max_row_w = 0
    total_h = GAP

    for svg_idx, svg in enumerate(svgs):
        light_entries: list[tuple[str, str, int, int, int, str, str, str]] = []
        dark_entries: list[tuple[str, str, int, int, int, str, str, str]] = []
        for size in sizes:
            png_path = work_dir / f"sheet-{svg_idx}-{size}.png"
            png_bytes, sw, sh = rasterize_svg(svg, png_path, converter, box_size=size)
            b64 = base64.b64encode(png_bytes).decode("ascii")
            tile_box = max(size, 64)
            label = f"{size}px"
            light_entries.append((label, b64, sw, sh, tile_box, LIGHT_BG, LIGHT_BORDER, LIGHT_TEXT))
            dark_entries.append((label, b64, sw, sh, tile_box, DARK_BG, DARK_BORDER, DARK_TEXT))

        rows.append((f"{svg.name} — Light", light_entries))
        rows.append((f"{svg.name} — Dark", dark_entries))

    for _, entries in rows:
        row_w = sum(e[4] + TILE_PAD * 2 for e in entries) + GAP * (len(entries) - 1)
        max_row_w = max(max_row_w, row_w)
        row_h = max(e[4] + TILE_PAD * 2 + LABEL_HEIGHT for e in entries)
        total_h += HEADER_HEIGHT + row_h + GAP

    canvas_w = max_row_w + GAP * 2
    fragments: list[str] = []
    y = GAP
    for title, entries in rows:
        fragments.append(
            f'  <text x="{GAP}" y="{y + 18}" font-family="sans-serif" font-size="13" '
            f'fill="{HEADER_TEXT}">{xml_escape(title)}</text>'
        )
        y += HEADER_HEIGHT
        row_h = max(e[4] + TILE_PAD * 2 + LABEL_HEIGHT for e in entries)
        x = GAP
        for label, b64, sw, sh, tile_box, bg, border, text_color in entries:
            tile_h = tile_box + TILE_PAD * 2 + LABEL_HEIGHT
            tile_svg, tw, _ = draw_tile_svg(
                x, y + (row_h - tile_h), b64, sw, sh, label, tile_box, bg, border, text_color
            )
            fragments.append(tile_svg)
            x += tw + GAP
        y += row_h + GAP

    return _wrap_canvas_svg(fragments, canvas_w, total_h), canvas_w, total_h


def _atomic_write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


# --- CLI ---


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render Light + Dark SVG contact sheets or side-by-side strips via rsvg-convert/resvg/inkscape."
    )
    parser.add_argument("svgs", nargs="+", type=Path, help="One or more input SVG files")
    parser.add_argument("-o", "--output", required=True, type=Path, help="Output PNG path")
    parser.add_argument(
        "--sizes",
        default=DEFAULT_SIZES,
        help=f"Comma-separated square render sizes (default: {DEFAULT_SIZES})",
    )
    parser.add_argument(
        "--strip",
        action="store_true",
        help="Render all SVGs side-by-side at a single size (concepts or animation keyframes)",
    )
    parser.add_argument(
        "--strip-size",
        type=int,
        default=DEFAULT_STRIP_SIZE,
        help=f"Square render size for --strip mode (default: {DEFAULT_STRIP_SIZE})",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    converter = detect_svg_converter()
    if converter is None:
        print(
            "ERROR: No SVG rasterizer found on PATH (install rsvg-convert, resvg, or inkscape).",
            file=sys.stderr,
        )
        return 1

    missing = [str(p) for p in args.svgs if not p.is_file()]
    if missing:
        print(f"ERROR: Missing SVG input file(s): {', '.join(missing)}", file=sys.stderr)
        return 1

    if args.strip and args.strip_size <= 0:
        print("ERROR: --strip-size must be a positive integer.", file=sys.stderr)
        return 1

    try:
        sizes = parse_sizes(args.sizes)
    except ValueError as exc:
        print(f"ERROR: Invalid --sizes value: {exc}", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory(prefix="contact-sheet-") as tmp:
        work_dir = Path(tmp)
        try:
            if args.strip:
                sheet_svg, _, _ = build_strip_sheet_svg(args.svgs, args.strip_size, work_dir, converter)
            else:
                sheet_svg, _, _ = build_contact_sheet_svg(args.svgs, sizes, work_dir, converter)
            sheet_svg_path = work_dir / "sheet.svg"
            sheet_svg_path.write_text(sheet_svg, encoding="utf-8")
            composite_png_path = work_dir / "composite.png"
            composite_bytes, out_w, out_h = rasterize_svg(sheet_svg_path, composite_png_path, converter)
        except (RuntimeError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        _atomic_write_bytes(args.output, composite_bytes)

    print(f"OK: Wrote {args.output} ({out_w}x{out_h})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
