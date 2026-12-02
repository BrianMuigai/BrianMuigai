#!/usr/bin/env python3
"""Stack a gh-ascii card vertically so it stays readable on narrow screens.

gh-ascii renders one wide card: the ASCII portrait on the left, the stats
column on the right. Scaled down to a phone width that layout becomes
unreadable, so this script rebuilds the same content as a narrow card with the
portrait on top and the stats underneath. The desktop SVG is left untouched.

Usage: stack_card.py <input.svg> <output.svg>
"""

import re
import sys

PAD = 28
GAP = 32
ASCII_FONT = 8
INFO_FONT = 16

TEXT_RE = re.compile(
    r'<text x="([\d.]+)" y="([\d.]+)"([^>]*)>(.*?)</text>', re.S
)
SVG_RE = re.compile(r"<svg\b([^>]*)>", re.S)
DIM_RE = re.compile(
    r'width="([\d.]+)"\s+height="([\d.]+)"\s+viewBox="0 0 ([\d.]+) ([\d.]+)"'
)
RECT_RE = re.compile(r'<rect\b([^>]*)/>', re.S)
FILL_RE = re.compile(r'fill="([^"]+)"')
STROKE_RE = re.compile(r'stroke="([^"]+)"')
LABEL_RE = re.compile(r'aria-label="([^"]*)"')


def build(input_path: str, output_path: str) -> None:
    svg = open(input_path, encoding="utf-8").read()

    dims = DIM_RE.search(svg)
    if not dims:
        raise SystemExit(f"{input_path}: expected width/height/viewBox on <svg>")
    width = float(dims.group(1))

    texts = TEXT_RE.findall(svg)
    portrait = [t for t in texts if f'font-size="{ASCII_FONT}"' in t[2]]
    info = [t for t in texts if f'font-size="{INFO_FONT}"' in t[2]]
    if not portrait or not info:
        raise SystemExit(f"{input_path}: could not split portrait and info text")

    info_x = float(info[0][0])
    min_y_portrait = min(float(t[1]) for t in portrait)
    max_y_portrait = max(float(t[1]) for t in portrait)
    min_y_info = min(float(t[1]) for t in info)
    max_y_info = max(float(t[1]) for t in info)

    # Put the portrait's visual top at PAD instead of the vertical centering
    # gh-ascii uses for the two-column layout.
    dy_portrait = PAD - (min_y_portrait - ASCII_FONT)
    portrait_bottom = max_y_portrait + dy_portrait + 6

    # First stats baseline sits one gap below the portrait.
    first_baseline = portrait_bottom + GAP + INFO_FONT
    dy_info = first_baseline - min_y_info
    dx_info = PAD - info_x

    portrait_right = info_x - GAP
    info_right = PAD + (width - PAD - info_x)
    new_width = round(max(portrait_right, info_right) + PAD)
    new_height = round(max_y_info + dy_info + 6 + PAD)

    rect = RECT_RE.search(svg)
    fill = FILL_RE.search(rect.group(1)).group(1) if rect else "#0d1117"
    stroke = STROKE_RE.search(rect.group(1)).group(1) if rect else "#30363d"
    label = LABEL_RE.search(svg)
    label_attr = f' aria-label="{label.group(1)}"' if label else ""

    portrait_svg = "\n  ".join(
        f'<text x="{x}" y="{y}"{attrs}>{inner}</text>'
        for x, y, attrs, inner in portrait
    )
    info_svg = "\n  ".join(
        f'<text x="{x}" y="{y}"{attrs}>{inner}</text>'
        for x, y, attrs, inner in info
    )

    stacked = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{new_width}" height="{new_height}" viewBox="0 0 {new_width} {new_height}" role="img"{label_attr}>
  <rect x="0.5" y="0.5" width="{new_width - 1}" height="{new_height - 1}" rx="8" fill="{fill}" stroke="{stroke}"/>
  <g transform="translate(0,{round(dy_portrait, 2)})">
  {portrait_svg}
  </g>
  <g transform="translate({round(dx_info, 2)},{round(dy_info, 2)})">
  {info_svg}
  </g>
</svg>
'''

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(stacked)

    print(
        f"{output_path}: {new_width}x{new_height} "
        f"(portrait {len(portrait)} lines, info {len(info)} lines)"
    )


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: stack_card.py <input.svg> <output.svg>")
    build(sys.argv[1], sys.argv[2])
