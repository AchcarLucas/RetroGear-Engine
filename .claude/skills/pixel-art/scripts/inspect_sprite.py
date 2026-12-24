"""
    Read-only pixel art inspector for RetroGear-Engine assets.

    Usage (from the repo root, with the project venv or system python + pygame):
        python3 .claude/skills/pixel-art/scripts/inspect_sprite.py assets/props/stone.png
        python3 .claude/skills/pixel-art/scripts/inspect_sprite.py new.png --palette assets/props/*.png
        python3 .claude/skills/pixel-art/scripts/inspect_sprite.py assets/landscapes/landscape_1.png --background
        python3 .claude/skills/pixel-art/scripts/inspect_sprite.py new.png --preview /tmp/preview

    It never modifies the inspected files. --preview writes nearest-neighbor
    upscaled copies on a checkerboard, and refuses any directory inside assets/.

    Exit code: 0 = no problems, 1 = problems found (non-binary alpha,
    colors outside the reference palette, broken mirror on a background),
    2 = refused (--preview inside assets/).

    The checker-dither count includes only blocks whose two colors are both
    opaque; dithering against transparency is not counted.
"""
import argparse
import collections
import os
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

NEIGHBORS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def hex_color(c):
    return f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}"


def load_pixels(path):
    surface = pygame.image.load(path)
    width, height = surface.get_size()
    pixels = [[tuple(surface.get_at((x, y))) for x in range(width)] for y in range(height)]
    return surface, width, height, pixels


def collect_palette(paths):
    palette = set()
    for path in paths:
        _, width, height, pixels = load_pixels(path)
        for y in range(height):
            for x in range(width):
                if pixels[y][x][3] > 0:
                    palette.add(pixels[y][x][:3])
    return palette


def analyze(path, palette=None, background=False):
    _, width, height, pixels = load_pixels(path)

    colors = collections.Counter()
    alphas = collections.Counter()
    edge_colors = collections.Counter()
    min_x, min_y, max_x, max_y = width, height, -1, -1

    for y in range(height):
        for x in range(width):
            c = pixels[y][x]
            alphas[c[3]] += 1
            if c[3] == 0:
                continue
            colors[c[:3]] += 1
            min_x, min_y = min(min_x, x), min(min_y, y)
            max_x, max_y = max(max_x, x), max(max_y, y)

            # edge pixel: opaque pixel touching transparency or the canvas border
            for dx, dy in NEIGHBORS:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < width and 0 <= ny < height) or pixels[ny][nx][3] == 0:
                    edge_colors[c[:3]] += 1
                    break

    # 2x2 checker blocks (a,b / b,a with a != b), counting opaque pixels only
    checker = 0
    for y in range(height - 1):
        for x in range(width - 1):
            a, b = pixels[y][x], pixels[y][x + 1]
            c, d = pixels[y + 1][x], pixels[y + 1][x + 1]
            if a == d and b == c and a != b and a[3] > 0 and b[3] > 0:
                checker += 1

    problems = []

    report = [f"=== {path}", f"  canvas: {width}x{height}"]

    # project rule: canvas width and height must be even
    if width % 2 or height % 2:
        problems.append(f"canvas {width}x{height} has an odd dimension (must be multiples of 2)")

    if max_x < 0:
        report.append("  (fully transparent)")
        return report, problems

    report.append(
        f"  bbox: ({min_x},{min_y})-({max_x},{max_y}) size={max_x - min_x + 1}x{max_y - min_y + 1}"
        f" | padding L={min_x} T={min_y} R={width - 1 - max_x} B={height - 1 - max_y}"
    )
    report.append(f"  opaque pixels: {sum(colors.values())} | colors: {len(colors)}")
    report.append(f"  alpha values: {dict(sorted(alphas.items()))}")

    non_binary = [a for a in alphas if a not in (0, 255)]
    if non_binary:
        problems.append(f"non-binary alpha values {sorted(non_binary)} (semi-transparency / AA)")

    report.append("  palette (by usage):")
    for c, n in colors.most_common():
        report.append(f"    {hex_color(c)}  {n}")

    report.append("  edge colors (pixels touching transparency or the canvas border):")
    total_edge = sum(edge_colors.values())
    for c, n in edge_colors.most_common(5):
        report.append(f"    {hex_color(c)}  {n}/{total_edge}")

    report.append(f"  2x2 checker blocks (ordered dither): {checker}")

    if palette is not None:
        outside = sorted(c for c in colors if c not in palette)
        if outside:
            problems.append(
                f"{len(outside)} color(s) outside reference palette: "
                + " ".join(hex_color(c) for c in outside[:24])
                + (" ..." if len(outside) > 24 else "")
            )

    if background:
        mirrored = sum(
            pixels[y][x] == pixels[y][width - 1 - x] for y in range(height) for x in range(width)
        )
        seam = sum(pixels[y][0] == pixels[y][width - 1] for y in range(height))
        report.append(f"  horizontal mirror: {mirrored}/{width * height} | seam col0==colN: {seam}/{height}")
        if mirrored != width * height and seam != height:
            problems.append("background is neither mirrored nor seam-matched (will show a seam when tiled)")

    return report, problems


def save_preview(path, out_dir, scale):
    surface = pygame.image.load(path)
    width, height = surface.get_size()
    k = scale or (8 if max(width, height) <= 128 else 2)
    out = pygame.Surface((width * k, height * k))
    cell = 8
    for y in range(0, height * k, cell):
        for x in range(0, width * k, cell):
            color = (200, 0, 200) if (x // cell + y // cell) % 2 else (230, 230, 230)
            out.fill(color, (x, y, cell, cell))
    # nearest-neighbor only: never smoothscale
    out.blit(pygame.transform.scale(surface, (width * k, height * k)), (0, 0))
    target = os.path.join(out_dir, os.path.basename(path))
    pygame.image.save(out, target)
    return target


def main():
    parser = argparse.ArgumentParser(description="Read-only pixel art inspector")
    parser.add_argument("files", nargs="+", help="PNG files to inspect")
    parser.add_argument("--palette", nargs="+", help="PNG files whose colors form the reference palette")
    parser.add_argument("--background", action="store_true", help="also check horizontal mirror/seam tiling")
    parser.add_argument("--preview", help="directory for nearest-neighbor upscaled previews (not inside assets/)")
    parser.add_argument("--scale", type=int, default=0, help="preview scale factor (default: auto)")
    args = parser.parse_args()

    if args.preview:
        preview_dir = os.path.realpath(args.preview)
        if "assets" in preview_dir.split(os.sep):
            print("refusing to write previews inside an assets/ directory", file=sys.stderr)
            return 2
        os.makedirs(preview_dir, exist_ok=True)

    palette = collect_palette(args.palette) if args.palette else None
    if palette is not None:
        print(f"reference palette: {len(palette)} colors from {len(args.palette)} file(s)")

    any_problem = False
    for path in args.files:
        report, problems = analyze(path, palette=palette, background=args.background)
        print("\n".join(report))
        for problem in problems:
            print(f"  PROBLEM: {problem}")
        any_problem = any_problem or bool(problems)
        if args.preview:
            print(f"  preview: {save_preview(path, preview_dir, args.scale)}")

    return 1 if any_problem else 0


if __name__ == "__main__":
    sys.exit(main())
