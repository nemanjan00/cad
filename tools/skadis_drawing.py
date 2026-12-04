"""Reference drawing of the IKEA SKÅDIS board: docs/skadis.svg.

Every number comes from cadlib/skadis.py (NOMINAL, WORST, SOURCES), so the
drawing can't drift from what the hooks and fit checks use. Each value is
tagged with where it comes from; to replace a value with a caliper
measurement, change it in skadis.py, set its SOURCES entry to "measured" and
re-run this script.

The sheet is sized in mm and drawn at 1.5:1: printed at 100 % it measures
true (check the scale bar).

    python tools/skadis_drawing.py
"""

from pathlib import Path

from cadlib.skadis import NOMINAL, SOURCES, WORST

OUT = Path(__file__).resolve().parents[1] / "docs" / "skadis.svg"

S = 1.5  # drawing scale
W, H = 300, 244  # sheet, mm
FRONT = (35, 124)  # sheet position of the board origin in the front view
SECTION_X = 212  # sheet x of the board front face in section A-A
ROWS = 3  # board rows shown (row 0 at the bottom)
COLS = 3  # slots in the even rows

INK = "#1b1f24"
DIM = "#1f5fa8"
CENTER = "#8a5a00"
TAGS = {  # source tag -> colour
    "measured": "#1a7f37",
    "community": "#9a6700",
    "one source": "#cf222e",
    "derived": "#6e7781",
}

b, w = NOMINAL, WORST


def f(v: float) -> str:
    return f"{v:g}"


def front(x: float, y: float) -> tuple[float, float]:
    """Board coordinates (mm, y up) -> sheet coordinates in the front view."""
    return FRONT[0] + S * x, FRONT[1] - S * y


def slots() -> list[tuple[float, float]]:
    """Slot centres shown in the front view, in board coordinates."""
    pts = []
    for r in range(ROWS):
        odd = r % 2
        for c in range(COLS - odd):
            pts.append((c * b.pitch + odd * b.pitch / 2, r * b.row_pitch))
    return pts


# board area shown: one slot end plus a margin beyond the outer slots
X0, X1 = -b.slot_w / 2 - 10, (COLS - 1) * b.pitch + b.slot_w / 2 + 10
Y0, Y1 = -b.slot_h / 2 - 5, (ROWS - 1) * b.row_pitch + b.slot_h / 2 + 5

out: list[str] = []


def add(s: str) -> None:
    out.append(s)


def text(x, y, s, size=3.2, anchor="middle", color=INK, weight="normal", rotate=None, italic=False):
    tr = f' transform="rotate({rotate} {x:.2f} {y:.2f})"' if rotate else ""
    st = ' font-style="italic"' if italic else ""
    add(
        f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" '
        f'fill="{color}" font-weight="{weight}"{st}{tr}>{s}</text>'
    )


def line(x1, y1, x2, y2, color=INK, width=0.25, dash=None, markers=False):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = ' marker-start="url(#arrow)" marker-end="url(#arrow)"' if markers else ""
    add(
        f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
        f'stroke="{color}" stroke-width="{width}"{d}{m}/>'
    )


def dim_h(x1, x2, y, label, ext=(), tag=None):
    """Horizontal dimension at sheet height ``y``; ``ext`` lists the sheet
    y each extension line starts from (one per end)."""
    for x, y_from in zip((x1, x2), ext):
        gap = 1 if y_from > y else -1
        line(x, y_from - gap, x, y - gap * 1.5, DIM, 0.18)
    line(x1, y, x2, y, DIM, 0.25, markers=True)
    text((x1 + x2) / 2, y - 1.2, label, color=DIM)
    if tag:
        text((x1 + x2) / 2, y + 3.6, SOURCES[tag], size=2.2, color=TAGS[SOURCES[tag]])


def dim_v(y1, y2, x, label, ext=()):
    """Vertical dimension at sheet x; ``ext`` lists the sheet x each
    extension line starts from."""
    for y, x_from in zip((y1, y2), ext):
        gap = 1 if x_from > x else -1
        line(x_from - gap, y, x - gap * 1.5, y, DIM, 0.18)
    line(x, y1, x, y2, DIM, 0.25, markers=True)
    mid = (y1 + y2) / 2
    text(x - 1.2, mid, label, color=DIM, rotate=-90)


def defs() -> None:
    add("<defs>")
    add(
        '<marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="2.8" '
        'markerHeight="2.8" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
        f'<path d="M0,1.5 L10,5 L0,8.5 z" fill="{DIM}"/></marker>'
    )
    add(
        '<pattern id="hatch" width="1.6" height="1.6" patternUnits="userSpaceOnUse" '
        'patternTransform="rotate(45)">'
        f'<line x1="0" y1="0" x2="0" y2="1.6" stroke="{INK}" stroke-width="0.18"/></pattern>'
    )
    add(
        '<pattern id="wall" width="2.4" height="2.4" patternUnits="userSpaceOnUse" '
        'patternTransform="rotate(-45)">'
        '<line x1="0" y1="0" x2="0" y2="2.4" stroke="#6e7781" stroke-width="0.25"/></pattern>'
    )
    add("</defs>")


def title() -> None:
    add(f'<rect x="4" y="4" width="{W - 8}" height="{H - 8}" fill="none" stroke="{INK}" stroke-width="0.5"/>')
    text(12, 16, "IKEA SKÅDIS pegboard: reference dimensions", 6, "start", weight="bold")
    text(
        12, 23,
        "All dimensions mm. Generated from cadlib/skadis.py by tools/skadis_drawing.py: do not edit by hand.",
        2.8, "start", "#57606a",
    )
    # source legend, top right
    x = W - 12
    for tag in reversed(TAGS):
        width = 3.5 + len(tag) * 1.6
        x -= width
        add(f'<rect x="{x:.2f}" y="12.6" width="2.4" height="2.4" rx="0.4" fill="{TAGS[tag]}"/>')
        text(x + 3.4, 14.9, tag, 2.6, "start", TAGS[tag])
        x -= 3
    text(W - 12, 22, "value source", 2.4, "end", "#57606a")


def front_view() -> None:
    (bx0, by1), (bx1, by0) = front(X0, Y0), front(X1, Y1)
    add(
        f'<rect x="{bx0:.2f}" y="{by0:.2f}" width="{bx1 - bx0:.2f}" height="{by1 - by0:.2f}" '
        f'fill="#eef1f4" stroke="{INK}" stroke-width="0.35" stroke-dasharray="4 1.2 0.6 1.2"/>'
    )
    r = S * b.slot_w / 2
    for cx, cy in slots():
        x, y = front(cx - b.slot_w / 2, cy + b.slot_h / 2)
        add(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{S * b.slot_w:.2f}" height="{S * b.slot_h:.2f}" '
            f'rx="{r:.2f}" fill="#ffffff" stroke="{INK}" stroke-width="0.45"/>'
        )
        sx, sy = front(cx, cy)
        ext_x, ext_y = S * b.slot_w / 2 + 1.5, S * b.slot_h / 2 + 1.5
        line(sx - ext_x, sy, sx + ext_x, sy, CENTER, 0.15, "3 0.8 0.5 0.8")
        line(sx, sy - ext_y, sx, sy + ext_y, CENTER, 0.15, "3 0.8 0.5 0.8")

    top = (ROWS - 1) * b.row_pitch  # top row y (an even row: COLS slots)
    _, y_top_edge = front(0, top + b.slot_h / 2)

    # pitch, centre to centre, above the top row
    xa, _ = front(b.pitch, 0)  # second pair: clear of section line A-A
    xb, _ = front(2 * b.pitch, 0)
    _, yc = front(0, top)
    dim_h(xa, xb, y_top_edge - 14, f"pitch {f(b.pitch)}", (yc, yc), "pitch")

    # slot width, below the last slot of the bottom row
    xr = (COLS - 1) * b.pitch
    x1, _ = front(xr - b.slot_w / 2, 0)
    x2, _ = front(xr + b.slot_w / 2, 0)
    _, y_slot_bottom = front(0, -b.slot_h / 2)
    y_w = front(0, Y0)[1] + 9
    dim_h(x1, x2, y_w, "", (y_slot_bottom, y_slot_bottom))
    text(x2 + 3, y_w - 1.2, f"slot width {f(b.slot_w)}", anchor="start", color=DIM)
    text(x2 + 3, y_w + 2.2, SOURCES["slot_w"], 2.2, "start", TAGS[SOURCES["slot_w"]])

    # end radius, leader to the top-right end of that slot
    ex, ey = front(xr + b.slot_w / 2 * 0.707, top + b.slot_h / 2 - b.slot_w / 2 + b.slot_w / 2 * 0.707)
    line(ex, ey, ex + 14, ey - 9, DIM, 0.18)
    line(ex + 14, ey - 9, ex + 21, ey - 9, DIM, 0.18)
    text(ex + 21.8, ey - 8, f"R{f(b.slot_w / 2)}", anchor="start", color=DIM)
    text(ex + 21.8, ey - 5.2, "= width / 2", 2.2, "start", TAGS["derived"])

    # slot length, left of the bottom-left slot
    x_left, _ = front(-b.slot_w / 2, 0)
    _, ya = front(0, b.slot_h / 2)
    _, yb = front(0, -b.slot_h / 2)
    x_dim = front(X0, 0)[0] - 7
    dim_v(ya, yb, x_dim, f"slot length {f(b.slot_h)}", (x_left, x_left))
    text(x_dim + 3.4, (ya + yb) / 2, SOURCES["slot_h"], 2.2, color=TAGS[SOURCES["slot_h"]], rotate=-90)

    # row pitch, right of the board: centre lines of the right column's rows
    x_rc, _ = front(xr + b.slot_w / 2, 0)
    _, r0 = front(0, 0)
    _, r1 = front(0, b.row_pitch)
    x_dim = front(X1, 0)[0] + 7
    x_r1, _ = front(xr - b.pitch / 2 + b.slot_w / 2, 0)  # odd row: last slot is half a pitch in
    dim_v(r1, r0, x_dim, f"row pitch {f(b.row_pitch)}", (x_rc, x_r1))
    text(x_dim + 3.4, (r0 + r1) / 2, SOURCES["row_pitch"], 2.2, color=TAGS[SOURCES["row_pitch"]], rotate=-90)

    # stagger, below the board: row 0 to row 1 centre
    _, y_bottom = front(0, Y0)
    xs0, _ = front(0, 0)
    xs1, _ = front(b.pitch / 2, 0)
    _, y_r0 = front(0, -b.slot_h / 2)
    _, y_r1 = front(0, b.row_pitch - b.slot_h / 2)
    dim_h(xs0, xs1, y_bottom + 9, f"stagger {f(b.pitch / 2)}", (y_r0, y_r1))
    text((xs0 + xs1) / 2, y_bottom + 12.6, "= pitch / 2", 2.2, color=TAGS["derived"])

    # section line A-A through the first column
    xa, _ = front(0, 0)
    ya0, ya1 = front(0, Y1 + 4)[1], front(0, Y0 - 4)[1]
    line(xa, ya0, xa, ya1, INK, 0.35, "5 1.2 0.8 1.2")
    for yy in (ya0, ya1):
        line(xa, yy, xa - 4, yy, INK, 0.45)
        add(f'<path d="M{xa - 5.2:.2f},{yy:.2f} l2,-1 l0,2 z" fill="{INK}"/>')
        text(xa + 2.2, yy + 1.2, "A", 3.4, "start", weight="bold")

    text(front((X0 + X1) / 2, 0)[0], y_bottom + 22, "FRONT VIEW  1.5 : 1", 3.6, weight="bold")
    text(front((X0 + X1) / 2, 0)[0], y_bottom + 26.4, "looking at the side parts hang on", 2.6, color="#57606a")


def section_view() -> None:
    """Section A-A through the first column, seen from the right: board front
    (where parts hang) on the left, the wall on the right."""
    fx = SECTION_X
    bx = fx + S * b.thickness
    wx = bx + S * b.wall_gap
    _, yt = front(0, Y1)
    _, yb = front(0, Y0)

    # board material between the slots cut by the section (rows 0, 2, ...)
    cuts = sorted(
        (r * b.row_pitch - b.slot_h / 2, r * b.row_pitch + b.slot_h / 2)
        for r in range(0, ROWS, 2)
    )
    edges = [Y0] + [v for c in cuts for v in c] + [Y1]
    for lo, hi in zip(edges[::2], edges[1::2]):
        _, y_hi = front(0, hi)
        _, y_lo = front(0, lo)
        add(
            f'<rect x="{fx:.2f}" y="{y_hi:.2f}" width="{bx - fx:.2f}" height="{y_lo - y_hi:.2f}" '
            f'fill="url(#hatch)" stroke="{INK}" stroke-width="0.45"/>'
        )
    # the board continues past the view: break lines
    for yy in (yt, yb):
        line(fx - 1.5, yy, bx + 1.5, yy, INK, 0.2, "1.2 0.8")

    # wall
    add(
        f'<rect x="{wx:.2f}" y="{yt - 6:.2f}" width="7" height="{yb - yt + 12:.2f}" '
        f'fill="url(#wall)" stroke="none"/>'
    )
    line(wx, yt - 6, wx, yb + 6, INK, 0.45)

    # slot centre lines
    for lo, hi in cuts:
        _, yc = front(0, (lo + hi) / 2)
        line(fx - 3, yc, bx + 3, yc, CENTER, 0.15, "3 0.8 0.5 0.8")

    # thickness and wall gap, above
    ydim = yt - 10
    dim_h(fx, bx, ydim, "", (yt, yt))
    text(fx - 2.5, ydim + 1, f"thickness {f(b.thickness)}", anchor="end", color=DIM)
    text(fx - 2.5, ydim + 4.4, SOURCES["thickness"], 2.2, "end", TAGS[SOURCES["thickness"]])
    dim_h(bx, wx, ydim, f"wall gap {f(b.wall_gap)}", (yt, yt - 6), "wall_gap")

    text(fx - 3, (yt + yb) / 2, "FRONT", 2.6, color="#57606a", rotate=-90)
    text(wx + 10.5, (yt + yb) / 2, "WALL", 2.6, color="#57606a", rotate=-90)
    text((fx + wx) / 2, yb + 22, "SECTION A–A  1.5 : 1", 3.6, weight="bold")
    text((fx + wx) / 2, yb + 26.4, "through a column of slots", 2.6, color="#57606a")


def table() -> None:
    rows = [
        ("Slot width", "slot_w", "inside jaws, across the middle of a slot; several slots"),
        ("Slot length", "slot_h", "inside jaws, end to end along the slot"),
        ("Slot end radius", None, "= slot width / 2 (full round ends)"),
        ("Pitch (in a row)", "pitch", "across 5 slots in a row (4 pitches), same edge to same edge, / 4"),
        ("Stagger", None, "= pitch / 2: every other row shifted half a pitch"),
        ("Row pitch", "row_pitch", "rows 0 to 4 in one column (4 row pitches), same edge to same edge, / 4"),
        ("Board thickness", "thickness", "outside jaws at several points, away from the edges"),
        ("Wall gap", "wall_gap", "depth gauge: board back face to wall, next to a spacer"),
    ]
    derived = {
        "Slot end radius": (b.slot_w / 2, w.slot_w / 2),
        "Stagger": (b.pitch / 2, w.pitch / 2),
    }
    cols = [(12, "Dimension"), (50, "Board field"), (80, "Nominal"), (100, "Worst"), (120, "Source"), (146, "How to measure")]
    y = 177
    for x, head in cols:
        text(x, y, head, 2.8, "start", weight="bold")
    line(10, y + 1.6, W - 10, y + 1.6, INK, 0.35)
    for name, field, how in rows:
        y += 5.4
        if field:
            nom, worst, src = getattr(b, field), getattr(w, field), SOURCES[field]
        else:
            (nom, worst), src = derived[name], "derived"
        cells = [name, field or "", f(nom), f(worst) if worst != nom else "–", src, how]
        for (x, _), s in zip(cols, cells):
            color = TAGS[src] if s == src else INK
            text(x, y, s, 2.8, "start", color, weight="bold" if s == src else "normal")
        line(10, y + 1.8, W - 10, y + 1.8, "#d0d7de", 0.15)
    text(
        12, y + 7,
        "Worst = the board the fit checks also pass on (cadlib.skadis.WORST). Print-tested: IntegratedHooks with default "
        "Hook() fit a real board (rfid-dispenser, PETG HF, 2026-12).",
        2.4, "start", "#57606a",
    )


def scale_bar() -> None:
    """50 mm of board at 1.5:1: on a print at 100 % it is 75 mm long."""
    x, y = W - 12 - S * 50, H - 17
    for i in range(5):
        fill = INK if i % 2 == 0 else "#ffffff"
        add(f'<rect x="{x + i * S * 10:.2f}" y="{y:.2f}" width="{S * 10:.2f}" height="1.6" fill="{fill}" stroke="{INK}" stroke-width="0.2"/>')
    for i in (0, 5):
        text(x + i * S * 10, y - 1.2, f"{i * 10}", 2.2)
    text(x + S * 25, y + 4.8, "scale check: 50 mm of board = 75 mm on paper at 100 %", 2.2, color="#57606a")


def main() -> None:
    add(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" '
        'font-family="DejaVu Sans, Helvetica, Arial, sans-serif">'
    )
    add("<title>IKEA SKÅDIS pegboard: reference dimensions</title>")
    defs()
    # white background keeps it readable in dark mode (as cadlib.render does)
    add(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    title()
    front_view()
    section_view()
    scale_bar()
    table()
    add("</svg>")
    OUT.write_text("\n".join(out) + "\n")
    print(f"wrote {OUT.relative_to(Path.cwd()) if OUT.is_relative_to(Path.cwd()) else OUT}")


if __name__ == "__main__":
    main()
