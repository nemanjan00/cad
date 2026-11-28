"""Fastener tolerance test print.

Each row tests one cavity type at several diameter adjustments (the numbers
engraved below each hole, in mm). Print in PETG HF, then for each row find the
best-fitting column and copy that value into cadlib/tolerances.py:

    M3/M2 hole    screw slides through freely, no wobble  -> CLEARANCE_HOLE
    M3/M2 nut     nut presses in by hand and stays         -> NUT_TRAP
    M3/M2 insert  insert melts in straight, holds torque   -> INSERT_HOLE

Clearance holes are tested without heads; set SCREW_HEAD the same way on a
real part.
"""

from build123d import *

from cadlib import fonts
from cadlib.fasteners import ClearanceHole, InsertHole, NutTrap, insert, nut, screw
from cadlib.project import Project, Render

BASE = 4.0  # plate thickness
BOSS_H = 8.0  # insert rows stand on bosses so the insert has full depth
BOSS_D = 8.0
PITCH_X = 11.0
PITCH_Y = 15.0
LABEL_W = 20.0  # left margin for row names
TEXT = 2.6
ENGRAVE = 0.4
FONT = "Noto Sans"  # must be installed; resolved by cadlib.fonts (no silent fallback)

INSERTS = {"M3": "M3-0.5-5.7", "M2": "M2-0.4-3"}  # cadlib.fasteners.INSERT_BRAND sizes

ROWS = [
    # (label, size, kind, adjustments)
    ("M3 hole", "M3", "hole", [0.0, 0.1, 0.2, 0.3, 0.4]),
    ("M2 hole", "M2", "hole", [0.0, 0.1, 0.2, 0.3, 0.4]),
    ("M3 nut", "M3", "nut", [0.1, 0.2, 0.3, 0.4, 0.5]),
    ("M2 nut", "M2", "nut", [0.1, 0.2, 0.3, 0.4, 0.5]),
    ("M3 ins", "M3", "insert", [-0.2, -0.1, 0.0, 0.1, 0.2]),
    ("M2 ins", "M2", "insert", [-0.2, -0.1, 0.0, 0.1, 0.2]),
]

COLS = max(len(r[3]) for r in ROWS)
WIDTH = LABEL_W + COLS * PITCH_X
DEPTH = len(ROWS) * PITCH_Y


def fmt(v: float) -> str:
    return f"{v:+.1f}".replace("0.", ".")


def hole_pos(row: int, col: int) -> tuple[float, float]:
    x = -WIDTH / 2 + LABEL_W + (col + 0.5) * PITCH_X
    y = DEPTH / 2 - (row + 0.5) * PITCH_Y + TEXT / 2  # leave room for the label below
    return x, y


class FastenerTest(Project):
    """Fastener tolerance test plate."""

    def build(self) -> Part:
        with BuildPart() as coupon:
            Box(WIDTH, DEPTH, BASE, align=(Align.CENTER, Align.CENTER, Align.MIN))

            for r, (label, size, kind, adjustments) in enumerate(ROWS):
                top = BOSS_H if kind == "insert" else BASE
                for c, adj in enumerate(adjustments):
                    x, y = hole_pos(r, c)
                    if kind == "insert":
                        with Locations((x, y, 0)):
                            Cylinder(BOSS_D / 2, BOSS_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
                    with Locations((x, y, top)):
                        if kind == "hole":
                            ClearanceHole(screw(size, 10), head=False, extra=adj)
                        elif kind == "nut":
                            NutTrap(nut(size), extra=adj)
                            ClearanceHole(screw(size, 10), head=False)
                        else:
                            InsertHole(insert(INSERTS[size]), extra=adj)

                # Engraved labels on the plate top.
                _, y = hole_pos(r, 0)
                with BuildSketch(Plane.XY.offset(BASE)) as labels:
                    with Locations((-WIDTH / 2 + 2, y)):
                        Text(label, TEXT, font_path=fonts.path(FONT), align=(Align.MIN, Align.CENTER))
                    for c, adj in enumerate(adjustments):
                        x, _ = hole_pos(r, c)
                        with Locations((x, y - PITCH_Y / 2 + TEXT / 2 + 0.3)):
                            Text(fmt(adj), TEXT * 0.8, font_path=fonts.path(FONT), align=(Align.CENTER, Align.CENTER))
                extrude(amount=-ENGRAVE, mode=Mode.SUBTRACT)
        return coupon.part

    def renders(self) -> list[Render]:
        return [Render("render.svg", self.part, direction=(-0.5, -1, 1.6), width_px=520)]


if __name__ == "__main__":
    FastenerTest.main()
