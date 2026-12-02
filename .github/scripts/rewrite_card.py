#!/usr/bin/env python3
"""Replace the Contact block in a gh-ascii card with a Skills block.

gh-ascii renders a Contact section (Email / Website / GitHub) that duplicates
the links already shown under the README. This rewrites that section in place,
keeping the card's palette and dot-leader style, and re-centers the stats
column. The card height is unchanged because the portrait is taller than the
stats column.

Usage: rewrite_card.py <card.svg>
"""

import re
import sys

INFO_COLS = 58
LINE_HEIGHT = 20
PAD = 28

# Skills shown instead of the contact details. Keep each value inside the
# card's 58-column stats panel.
SKILLS = [
    ("Backend", "Java, Spring Boot, Python, Node.js"),
    ("Integration", "REST, RabbitMQ, webhooks"),
    ("Reliability", "offline-first, idempotency, retries"),
    ("Security", "OAuth 2.0, JWT, audit trails"),
    ("AI", "LangGraph, MCP, human-in-the-loop"),
    ("Mobile", "Android, Kotlin, Compose, Flutter"),
]

TEXT_RE = re.compile(
    r'<text x="([\d.]+)" y="([\d.]+)"([^>]*)>(.*?)</text>', re.S
)
SPAN_RE = re.compile(r'<tspan fill="([^"]+)">(.*?)</tspan>', re.S)
SVG_RE = re.compile(r"<svg\b([^>]*)>", re.S)
DIM_RE = re.compile(
    r'width="([\d.]+)"\s+height="([\d.]+)"\s+viewBox="0 0 ([\d.]+) ([\d.]+)"'
)


def escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def plain(inner: str) -> str:
    return re.sub(r"<[^>]+>", "", inner)


def header_line(label: str, rule: str, header: str) -> str:
    pad = "─" * max(0, INFO_COLS - len(label) - 3)
    return (
        f'<tspan fill="{rule}">─</tspan>'
        f'<tspan fill="{header}"> {label} </tspan>'
        f'<tspan fill="{rule}">{pad}</tspan>'
    )


def kv_line(key: str, value: str, key_c: str, dots_c: str, value_c: str) -> str:
    dots = "." * max(2, INFO_COLS - len(key) - len(value) - 6)
    return (
        f'<tspan fill="{key_c}">. {escape(key)}: </tspan>'
        f'<tspan fill="{dots_c}">{dots}</tspan>'
        f'<tspan fill="{value_c}"> {escape(value)}</tspan>'
    )


def rewrite(path: str) -> None:
    svg = open(path, encoding="utf-8").read()

    dims = DIM_RE.search(svg)
    if not dims:
        raise SystemExit(f"{path}: missing width/height/viewBox")
    svg_width = float(dims.group(1))
    svg_height = float(dims.group(2))

    texts = [
        {"x": float(x), "y": float(y), "attrs": attrs, "inner": inner}
        for x, y, attrs, inner in TEXT_RE.findall(svg)
    ]
    info = [t for t in texts if 'font-size="16"' in t["attrs"]]
    info.sort(key=lambda t: t["y"])
    if not info:
        raise SystemExit(f"{path}: no stats text found")

    contact_idx = None
    for i, line in enumerate(info):
        text = plain(line["inner"])
        if "Contact" in text and text.strip().startswith("─"):
            contact_idx = i
            break
    if contact_idx is None:
        print(f"{path}: no Contact block found; leaving it as-is")
        return

    # The block runs from the Contact header to the next header line.
    end_idx = len(info)
    for j in range(contact_idx + 1, len(info)):
        if plain(info[j]["inner"]).strip().startswith("─"):
            end_idx = j
            break

    header_spans = SPAN_RE.findall(info[contact_idx]["inner"])
    rule_c = header_spans[0][0]
    header_c = header_spans[1][0]

    kv_spans = SPAN_RE.findall(info[contact_idx + 1]["inner"])
    key_c, dots_c, value_c = [fill for fill, _ in kv_spans[:3]]

    skills = [
        {
            "x": info[0]["x"],
            "attrs": info[0]["attrs"],
            "inner": header_line("Skills", rule_c, header_c),
        }
    ]
    for key, value in SKILLS:
        skills.append(
            {
                "x": info[0]["x"],
                "attrs": info[0]["attrs"],
                "inner": kv_line(key, value, key_c, dots_c, value_c),
            }
        )

    info = info[:contact_idx] + skills + info[end_idx:]

    # Re-center the stats column against the portrait, which is unchanged.
    content_height = svg_height - 2 * PAD
    info_height = len(info) * LINE_HEIGHT
    if info_height > content_height:
        raise SystemExit(
            f"{path}: stats column ({info_height}px) would outgrow the card "
            f"({content_height}px); increase the card height first"
        )
    info_top = PAD + (content_height - info_height) / 2
    first_baseline = info_top + LINE_HEIGHT - 5

    info_svg = "\n  ".join(
        f'<text x="{line["x"]}" y="{round(first_baseline + i * LINE_HEIGHT, 2)}"'
        f'{line["attrs"]}>{line["inner"]}</text>'
        for i, line in enumerate(info)
    )

    # Drop every stats text element, then append the rebuilt column.
    rendered = TEXT_RE.sub(
        lambda m: "" if 'font-size="16"' in m.group(3) else m.group(0), svg
    )
    rendered = rendered.replace("</svg>", f"  {info_svg}\n</svg>")

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(rendered)

    print(
        f"{path}: Contact -> Skills "
        f"({len(info)} stats lines, {round(svg_width)}x{round(svg_height)})"
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: rewrite_card.py <card.svg>")
    rewrite(sys.argv[1])
