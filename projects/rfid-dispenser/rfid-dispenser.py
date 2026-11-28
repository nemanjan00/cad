"""Gravity-feed (FIFO) dispenser for RFID cards, hanging on SKÅDIS.

Cards are loaded at the open top and the stack drops under its own weight;
the bottom card slides out forward through an exit slot in the front wall,
pushed with a thumb through a notch in the floor. The slot is taller than
one card and shorter than two, so the card above stays behind.

The card is a parameter (``CARD``) with a thickness *range*, and the exit
slot is checked against it geometrically: the thickest card slides out with
room to spare, two of the thinnest are caught by the front wall.

Modelled in the cadlib.skadis frame (back face on XY at z=0, +Y up, hooks
along -Z): the cards lie flat in XZ, long side away from the board, and
leave toward +Z. Printed upright (floor on the bed).
"""

from dataclasses import dataclass
from functools import cached_property

from build123d import *

from cadlib.project import CheckFailed, Render
from cadlib.skadis import GluedHooks, IntegratedHooks, SkadisProject, slot_positions


@dataclass(frozen=True)
class Card:
    name: str
    length: float
    width: float
    corner_r: float
    t_min: float  # thickness range of the cards you actually have
    t_max: float


# ISO/IEC 7810 ID-1 (CR80). Thin ISO cards: 0.76-0.84 mm.
ISO_ID1 = Card("ISO ID-1", 85.60, 53.98, 3.18, 0.76, 0.84)
# Cheap 125 kHz clamshell cards. ESTIMATE: ~1.8 mm, often a bit larger than
# ID-1. Measure a few with calipers before printing.
CLAMSHELL = Card("clamshell", 86.0, 54.0, 3.18, 1.70, 1.90)

# --- Card and capacity -----------------------------------------------------
CARD = ISO_ID1
CAPACITY = 90  # cards of t_max (3x the 30 x 0.76 mm of the first OpenSCAD version)

# --- Exit slot -------------------------------------------------------------
LAYER_H = 0.2  # slicer layer height: the slot top is printed on this grid
EXIT_MIN = 0.15  # the thickest card clears the slot by at least this
BLOCK_MIN = 0.2  # the front wall overlaps the second (thinnest) card by at least this


def default_slot(card: Card) -> float:
    """Halfway between one thick card and two thin ones, on the layer grid."""
    mid = (card.t_max + 2 * card.t_min) / 2
    return round(mid / LAYER_H) * LAYER_H


SLOT = default_slot(CARD)  # exit slot height above the floor

# --- Body ------------------------------------------------------------------
CLEARANCE = 0.5  # per side around the card, so the stack drops without tilting
GAP_MIN = 0.3  # the stack check fails below this gap per side
WALL = 2.0  # sides and front
FLOOR = 2.0  # on the layer grid, so the slot top is too
TOP_MARGIN = 2.0  # above a full stack
LEAD_IN = 1.0  # chamfer around the loading opening
CORNER_R = 5.0  # outer vertical front edges
LINTEL = 4.0  # front wall between the exit slot and the fill window
WINDOW_W = 20.0  # fill-level window in the front wall, up to the top
THUMB_W = 18.0  # thumb notch in the floor, open at the front
THUMB_DEPTH = 28.0  # from the front face
THUMB_REACH_MIN = 15.0  # the notch reaches this far under the card
# IntegratedHooks(): one print; printed upright the hook tails need supports.
# GluedHooks(): no supports; hooks printed flat and glued into a thicker back.
# TClips() don't work here: the handles would be inside the full magazine.
MOUNT = IntegratedHooks()

# --- Derived ---------------------------------------------------------------
BACK = GluedHooks().socket_depth + GluedHooks().boss_floor if isinstance(MOUNT, GluedHooks) else WALL
CAV_W = CARD.width + 2 * CLEARANCE  # X
CAV_L = CARD.length + 2 * CLEARANCE  # Z
CAV_R = CARD.corner_r + CLEARANCE
OUT_W = CAV_W + 2 * WALL
OUT_D = BACK + CAV_L + WALL
STACK_H = CAPACITY * CARD.t_max
HEIGHT = FLOOR + STACK_H + TOP_MARGIN
CAV_Z = BACK + CAV_L / 2  # cavity (and card) center


def level(y: float) -> Plane:
    """Horizontal plane at height y; local x = X, local y = -Z."""
    return Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))


def outline(y: float, h: float, w: float, l: float, r: float, forward: float = 0.0) -> Part:
    """Rounded rectangle (w along X, l along Z, centred on the cavity),
    extruded from height y by h. ``forward`` stretches it toward +Z: the
    volume a card sweeps when slid out that far."""
    with BuildPart() as p:
        with BuildSketch(level(y)):
            with Locations((0, -(CAV_Z + forward / 2))):
                RectangleRounded(w, l + forward, r)
        extrude(amount=h)
    return p.part


def card_volume(y: float, t: float, grow: float = 0.0, forward: float = 0.0) -> Part:
    """A card (or stack of height ``t``) lying on height y, grown by ``grow``
    per side."""
    return outline(y, t, CARD.width + 2 * grow, CARD.length + 2 * grow, CARD.corner_r + grow, forward)


class RfidDispenser(SkadisProject):
    """Gravity-feed RFID card dispenser for SKÅDIS."""

    MOUNT = MOUNT

    @cached_property
    def hooks(self) -> list[Pos]:
        hooks = slot_positions(cols=2, rows=2, row_step=2)
        top = max(p.position.Y for p in hooks)
        return [Pos(0, HEIGHT - 10 - top, 0) * p for p in hooks]

    @cached_property
    def hung(self) -> Part:
        exit_travel = CAV_L  # far enough that the slot cuts through the front wall
        window_y = FLOOR + SLOT + LINTEL
        with BuildPart() as d:
            Box(OUT_W, HEIGHT, OUT_D, align=(Align.CENTER, Align.MIN, Align.MIN))
            fillet(d.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], CORNER_R)
            # Magazine, open at the top, with a lead-in for loading.
            insert(outline(FLOOR, HEIGHT, CAV_W, CAV_L, CAV_R), mode=Mode.SUBTRACT)
            chamfer(d.faces().sort_by(Axis.Y)[-1].inner_wires()[0].edges(), LEAD_IN)
            # Exit slot: the cavity outline stretched out through the front wall.
            insert(outline(FLOOR, SLOT, CAV_W, CAV_L, CAV_R, forward=exit_travel), mode=Mode.SUBTRACT)
            # Thumb notch: through the floor, round inner end, open at the front.
            with BuildSketch(level(-1)):
                with Locations((0, -OUT_D)):
                    SlotOverall(2 * THUMB_DEPTH, THUMB_W, rotation=90)
            extrude(amount=FLOOR + 1 + SLOT / 2, mode=Mode.SUBTRACT)
            # Fill-level window: front wall, round bottom, open at the top.
            win_len = 2 * (HEIGHT - window_y) + WINDOW_W
            with BuildSketch(Plane.XY.offset(BACK + CAV_L - 1)):
                with Locations((0, window_y + win_len / 2)):
                    SlotOverall(win_len, WINDOW_W, rotation=90)
            extrude(amount=WALL + 2, mode=Mode.SUBTRACT)
            self.MOUNT.add(self.hooks)
        return d.part

    def build(self) -> Part:
        # Print upright: Y (up on the board) becomes Z (up on the bed).
        part = Rot(90, 0, 0) * self.hung
        return part.moved(Pos(0, 0, -part.bounding_box().min.Z))

    # --- checks ------------------------------------------------------------

    def check(self) -> None:
        super().check()  # mounting on SKÅDIS
        problems = self.card_problems()
        if problems:
            raise CheckFailed("; ".join(problems))

    def card_problems(self) -> list[str]:
        out = []
        tol = 1e-3
        body = self.hung
        if CARD.t_max >= 2 * CARD.t_min:
            out.append(f"{CARD.name}: t_max {CARD.t_max} >= 2 x t_min: no slot can separate them")

        # The slot top sits on the slicer's layer grid (printed upright).
        for name, z in [("FLOOR", FLOOR), ("FLOOR + SLOT", FLOOR + SLOT)]:
            if abs(z / LAYER_H - round(z / LAYER_H)) > 1e-6:
                out.append(f"{name} = {z:.3f} is not a multiple of LAYER_H {LAYER_H}: the slicer will round it")

        # A full stack of the thickest cards fits with a real gap all round.
        stack = card_volume(FLOOR, STACK_H, grow=GAP_MIN)
        if (stack & body).volume > tol:
            out.append(f"{CAPACITY} cards don't fit the magazine with {GAP_MIN} mm per side")
        if FLOOR + STACK_H > HEIGHT:
            out.append("the full stack sticks out of the top")

        # One card (thickest, plus margin) slides all the way out.
        first = card_volume(FLOOR, CARD.t_max + EXIT_MIN, forward=OUT_D)
        if (first & body).volume > tol:
            out.append(f"a {CARD.t_max} mm card doesn't slide out with {EXIT_MIN} mm to spare (SLOT {SLOT:.2f})")

        # The second card (two thinnest stacked) is caught by the front wall.
        second = card_volume(FLOOR + CARD.t_min, CARD.t_min, forward=OUT_D)
        caught = second & body
        overlap = caught.bounding_box().size.Y if caught.volume > tol else 0.0
        if overlap < BLOCK_MIN - 1e-6:
            out.append(f"the front wall overlaps a second {CARD.t_min} mm card by only {overlap:.2f} mm "
                       f"(need {BLOCK_MIN}): it would dispense doubles (SLOT {SLOT:.2f})")

        # The thumb reaches the bottom card through the floor notch.
        reach = (CAV_Z + CARD.length / 2) - (OUT_D - THUMB_DEPTH)
        if reach < THUMB_REACH_MIN:
            out.append(f"thumb notch reaches only {reach:.1f} mm under the card (need {THUMB_REACH_MIN})")

        print(f"cards ({CARD.name}, {CARD.t_min}-{CARD.t_max} mm): slot {SLOT:.2f} mm, "
              f"one card clears by {SLOT - CARD.t_max:.2f}, two caught by {overlap:.2f}, "
              f"holds {CAPACITY} (~{int(STACK_H / CARD.t_min)} thin), thumb reach {reach:.1f} mm")
        return out

    # --- previews ----------------------------------------------------------

    @cached_property
    def stack(self) -> Part:
        """Cards for previews: a part-full stack with the bottom card half out."""
        n = 20
        cards = [Pos(0, 0, CARD.length / 2) * card_volume(FLOOR, CARD.t_max)]
        cards += [card_volume(FLOOR + i * CARD.t_max, CARD.t_max) for i in range(1, n)]
        return Compound(cards)

    def preview(self):
        return super().preview() + [("cards", self.stack, 0.8)]

    def renders(self) -> list[Render]:
        parts = [p for _, p in self.parts]
        return [
            Render("render.svg", [*parts, self.stack, self.board], direction=(1.0, 0.6, 1.4), up=(0, 1, 0)),
            Render("render_bottom.svg", [*parts, self.stack], direction=(0.8, -1.0, 1.3), up=(0, 1, 0)),
        ]


if __name__ == "__main__":
    RfidDispenser.main()
