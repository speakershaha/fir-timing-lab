"""Generate the README figure from verified model results. No font or web assets."""
import argparse
from pathlib import Path
from xml.sax.saxutils import escape
from xml.etree import ElementTree

from model import example, margins, mixed_edge_bug, propagate
from oracle import crosscheck


def render():
    ink, slate = "#132e40", "#466174"
    positive, negative = "#007362", "#b53e2c"
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="550" '
           'viewBox="0 0 1080 550" role="img" aria-labelledby="title desc">',
           '<title id="title">Hold slack by uncertainty and buffer setting</title>']

    def rect(x, y, w, h, color):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')

    def label(x, y, text, size=20, color=ink, weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, sans-serif" '
                   f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">'
                   f'{escape(text)}</text>')

    rows = []
    for u, pad in [(10, False), (13, False), (13, True)]:
        g = example(pad)
        states = propagate(g)
        slacks = margins(g, states, u)
        crosscheck(g, u, states, slacks)
        rows.append((u, pad, mixed_edge_bug(g, states, u), min(slacks.values())))
    desc = ". ".join(f"{u} ps, buffer {pad}: mixed {bad:+d}, paired {ok:+d} ps"
                     for u, pad, bad, ok in rows)
    svg.append(f'<desc id="desc">{escape(desc)}</desc>')
    rect(0, 0, 1080, 550, "#f7fafb")
    rect(0, 0, 1080, 98, ink)
    label(34, 43, "One path, two hold verdicts", 32, "#ffffff", 700)
    label(35, 76, "Negative slack fails. Each pair uses the same input transitions.", 20, "#cee1ec")
    label(1044, 42, "SYNTHETIC MODEL", 16, "#7cdec6", 700, "end")
    label(1044, 74, "Hold slack in ps", 19, "#ffffff", 400, "end")
    zero, scale = 718, 43
    for i, (u, pad, bad, good) in enumerate(rows):
        y = 148 + 114*i
        rect(20, y, 1040, 104, "#ffffff" if i != 1 else "#e9f0f4")
        label(36, y+44, f"{u} ps", 26, ink, 700)
        label(36, y+75, "Buffered" if pad else "Original", 18, slate)
        for offset, name, value in [(30, "Mixed edges", bad), (75, "Paired edges", good)]:
            label(202, y+offset+7, name, 20, ink, 700 if offset == 75 else 400)
            end = zero + scale*value
            color = negative if value < 0 else positive
            rect(min(zero, end), y+offset-12, abs(end-zero), 24, color)
            label(end+(-10 if value<0 else 10), y+offset+7, f"{value:+d}", 22,
                  color, 700, "end" if value < 0 else "start")
    label(36, 132, "Uncertainty", 18, slate, 700)
    label(202, 132, "Calculation", 18, slate, 700)
    for tick in range(-6, 7, 2):
        x = zero + scale*tick
        label(x, 132, f"{tick:+d}" if tick else "0", 18, slate, 700, "middle")
        rect(x-1, 139, 2, 8, slate)
    rect(zero-1, 145, 2, 336, ink)
    label(36, 524, "Worst paired slack", 20, ink, 700)
    label(244, 524, "Use arrival and hold from the same transition, then take the minimum.", 20, slate)
    return "\n".join(svg + ["</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = Path(__file__).with_name("hold.svg")
    svg = render()
    ElementTree.fromstring(svg)
    if args.check:
        if path.read_text(encoding="utf8") != svg:
            raise SystemExit("Stale hold.svg. Run python figure.py")
        print("PASS hold.svg matches verified results")
    else:
        path.write_bytes(svg.encode("utf8"))
