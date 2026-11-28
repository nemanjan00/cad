"""Gravity-feed (FIFO) dispenser for RFID cards, hanging on SKÅDIS.

Cards are loaded at the open top and the stack drops under its own weight;
the bottom card slides out forward under a gate, pushed with a thumb through
a notch in the floor. The gap under the gate is taller than one card and
shorter than two, so the card above stays behind.

The gate is a separate plate, printed flat, that slides down grooves at the
front of the magazine and stands on two feet on the floor. The feet set the
exit slot: printed in the XY plane they are accurate, there is no bridge to
sag, and the floor's own height cancels out (cards and feet stand on the
same surface). A tight or loose slot means printing another gate (~10 g),
not another body; variants are exported, each with its slot engraved.

The card is a parameter (``CARD``) with a thickness *range*, and every gate
is checked against it geometrically: the thickest card slides out with room
to spare, two of the thinnest are caught.

Modelled in the cadlib.skadis frame (back face on XY at z=0, +Y up, hooks
along -Z): the cards lie flat in XZ, long side away from the board, and
leave toward +Z. Body printed upright (floor on the bed).
"""

from dataclasses import dataclass
from functools import cached_property

from build123d import *

from cadlib import fonts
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
# Cheap 125 kHz clamshell cards, ~1.8 mm (owner). Range and outline are an
# ESTIMATE (clamshells run a bit larger than ID-1): measure a few; for
# t_max take the thickest point across the card (they bulge in the middle).
CLAMSHELL = Card("clamshell", 86.0, 54.0, 3.18, 1.70, 1.90)

# --- Card and capacity -----------------------------------------------------
CARD = CLAMSHELL
# 3x the magazine height of the first OpenSCAD version (30 x 0.76 = 22.8 mm).
STACK_H = 3 * 30 * 0.76
CAPACITY = int(STACK_H / CARD.t_max)  # cards of t_max

# --- Exit slot (set by the gate) -------------------------------------------
EXIT_MIN = 0.15  # the thickest card clears the slot by at least this
BLOCK_MIN = 0.2  # the gate overlaps the second (thinnest) card by at least this
SLOT_STEP = 0.05  # slot values are rounded to this


def default_slot(card: Card) -> float:
    """Halfway between one thick card and two thin ones."""
    mid = (card.t_max + 2 * card.t_min) / 2
    return round(round(mid / SLOT_STEP) * SLOT_STEP, 3)


SLOT = default_slot(CARD)  # the gate shown and checked as mounted
GATE_VARIANTS = (-0.2, 0.0, 0.2)  # extra gates exported for tuning (SLOT + each)

# --- Body ------------------------------------------------------------------
CLEARANCE = 0.5  # per side around the card, so the stack drops without tilting
GAP_MIN = 0.3  # the stack check fails below this gap per side
BACK_WALL = 2.0
SKIN = 1.2  # side wall outside the gate grooves
FLOOR = 2.0
TOP_MARGIN = 2.0  # above a full stack
LEAD_IN = 1.0  # chamfer around the loading opening
CORNER_R = 2.5  # outer vertical front edges
LIP_T = 2.0  # front lips holding the gate in its grooves
THUMB_W = 18.0  # thumb notch in the floor, open at the front
THUMB_DEPTH = 28.0  # from the front face
THUMB_REACH_MIN = 15.0  # the notch reaches this far under the card
# IntegratedHooks(): one print; printed upright the hook tails need supports.
# GluedHooks(): no supports; hooks printed flat and glued into a thicker back.
# TClips() don't work here: the handles would be inside the full magazine.
MOUNT = IntegratedHooks()

# --- Gate ------------------------------------------------------------------
GATE_T = 3.0  # plate thickness (Z)
GROOVE = 2.0  # how far the gate's edges reach into the side walls (X)
GATE_PLAY = 0.25  # per side in the grooves. UNCALIBRATED sliding fit
LINTEL = 6.0  # solid gate between the slot and the fill window
WINDOW_W = 20.0  # fill-level window in the gate
TAB = 5.0  # gate sticks up this far above the body, to pull it out
LABEL_H = 5.0  # engraved slot value on the gate's top bar
LABEL_DEPTH = 0.4

# --- Slot test coupon -------------------------------------------------------
# The bottom of the body (floor, grooves, lips, thumb notch; ~22 g) to
# try GATE_PLAY and the gates with real cards before the full print.
SLOT_TEST_H = 12.0

# --- Derived ---------------------------------------------------------------
BACK = GluedHooks().socket_depth + GluedHooks().boss_floor if isinstance(MOUNT, GluedHooks) else BACK_WALL
SIDE = GROOVE + SKIN
CAV_W = CARD.width + 2 * CLEARANCE  # X
CAV_L = CARD.length + 2 * CLEARANCE  # Z
CAV_R = CARD.corner_r + CLEARANCE
CAV_Z = BACK + CAV_L / 2  # cavity (and card) center
FRONT = BACK + CAV_L  # cavity front = groove back
OUT_W = CAV_W + 2 * SIDE
OUT_D = FRONT + GATE_T + 2 * GATE_PLAY + LIP_T
HEIGHT = FLOOR + STACK_H + TOP_MARGIN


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


def gate(slot: float) -> Part:
    """Gate in the board frame, as mounted: feet on the floor in the grooves,
    back face against the front of the cavity (plus play)."""
    edge = CAV_W / 2 + GROOVE - GATE_PLAY  # outer edge, in the groove
    foot = CAV_W / 2 + GATE_PLAY  # feet stay outside the card path even with play
    top = HEIGHT + TAB
    bar = TAB + LABEL_H + 2  # top bar, carries the label
    win_lo, win_hi = FLOOR + slot + LINTEL, top - bar
    z0 = FRONT + GATE_PLAY
    profile = [(-edge, FLOOR), (-foot, FLOOR), (-foot, FLOOR + slot), (foot, FLOOR + slot),
               (foot, FLOOR), (edge, FLOOR), (edge, top), (-edge, top)]
    with BuildPart() as g:
        with BuildSketch(Plane.XY.offset(z0)):
            Polygon(*profile, align=None)
            with Locations((0, (win_lo + win_hi) / 2)):
                SlotOverall(win_hi - win_lo, WINDOW_W, rotation=90, mode=Mode.SUBTRACT)
        extrude(amount=GATE_T)
        with BuildSketch(Plane.XY.offset(z0 + GATE_T)):
            with Locations((0, top - bar / 2)):
                Text(f"{slot:.2f}", LABEL_H, font_path=fonts.path("Noto Sans"))
        extrude(amount=-LABEL_DEPTH, mode=Mode.SUBTRACT)
    return g.part


def arrow(start: tuple, end: tuple, r: float = 0.8) -> Part:
    """Arrow solid from start to end, for README drawings."""
    a, b = Vector(*start), Vector(*end)
    d = b - a
    head = min(6 * r, d.length / 2)
    plane = Plane(origin=a, z_dir=d)
    shaft = plane * Cylinder(r, d.length - head, align=(Align.CENTER, Align.CENTER, Align.MIN))
    tip = plane * Pos(0, 0, d.length - head) * Cone(2.5 * r, 0, head, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return shaft + tip


def gate_name(slot: float) -> str:
    return f"gate_{slot:.2f}"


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
        groove_d = GATE_T + 2 * GATE_PLAY
        with BuildPart() as d:
            Box(OUT_W, HEIGHT, OUT_D, align=(Align.CENTER, Align.MIN, Align.MIN))
            fillet(d.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], CORNER_R)
            # Magazine, open at the top, with a lead-in for loading.
            insert(outline(FLOOR, HEIGHT, CAV_W, CAV_L, CAV_R), mode=Mode.SUBTRACT)
            chamfer(d.faces().sort_by(Axis.Y)[-1].inner_wires()[0].edges(), LEAD_IN)
            # Gate grooves: down to the floor surface, which the feet stand on.
            with Locations((0, FLOOR, FRONT)):
                Box(CAV_W + 2 * GROOVE, HEIGHT, groove_d,
                    align=(Align.CENTER, Align.MIN, Align.MIN), mode=Mode.SUBTRACT)
            # Front open between the lips, full height: cards leave under the gate.
            with Locations((0, FLOOR, FRONT - CAV_R)):
                Box(CAV_W, HEIGHT, OUT_D, align=(Align.CENTER, Align.MIN, Align.MIN), mode=Mode.SUBTRACT)
            # Thumb notch: through the floor, round inner end, open at the front.
            with BuildSketch(level(-1)):
                with Locations((0, -OUT_D)):
                    SlotOverall(2 * THUMB_DEPTH, THUMB_W, rotation=90)
            extrude(amount=FLOOR + 2, mode=Mode.SUBTRACT)
            self.MOUNT.add(self.hooks)
        return d.part

    @cached_property
    def gates(self) -> dict[float, Part]:
        """Every exported gate (board frame), by slot height; always includes SLOT."""
        slots = sorted({round(SLOT + v, 3) for v in (0.0, *GATE_VARIANTS)})
        return {s: gate(s) for s in slots}

    @cached_property
    def slot_test(self) -> Part:
        """Bottom SLOT_TEST_H of the body (board frame). Also what the card
        sweeps are checked against: everything they can touch is in it."""
        return self.hung & Box(OUT_W + 2, SLOT_TEST_H, OUT_D + 2, align=(Align.CENTER, Align.MIN, Align.MIN))

    def build(self) -> Part:
        # Print upright: Y (up on the board) becomes Z (up on the bed).
        part = Rot(90, 0, 0) * self.hung
        return part.moved(Pos(0, 0, -part.bounding_box().min.Z))

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        # Gates lie on their back face (the one the cards touch); label up.
        gates = [(gate_name(s), g.moved(Pos(0, 0, -g.bounding_box().min.Z)), 1)
                 for s, g in self.gates.items()]
        coupon = Rot(90, 0, 0) * self.slot_test
        coupon = coupon.moved(Pos(0, 0, -coupon.bounding_box().min.Z))
        return super().extra_parts() + gates + [("slot_test", coupon, 1)]

    # --- checks ------------------------------------------------------------

    def check(self) -> None:
        super().check()  # mounting on SKÅDIS
        problems = self.card_problems()
        if problems:
            raise CheckFailed("; ".join(problems))

    def card_problems(self) -> list[str]:
        out = []
        tol = 1e-3
        # Card sweeps only reach the bottom few mm: check them against the
        # coupon (~10x faster than the full body; the grooves are prismatic).
        body = self.slot_test
        if FLOOR + 2 * CARD.t_max + EXIT_MIN > SLOT_TEST_H:
            out.append(f"SLOT_TEST_H {SLOT_TEST_H} is too low for {CARD.name} cards")
        if CARD.t_max >= 2 * CARD.t_min:
            out.append(f"{CARD.name}: t_max {CARD.t_max} >= 2 x t_min: no slot can separate them")

        # A full stack of the thickest cards fits with a real gap all round.
        stack = card_volume(FLOOR, STACK_H, grow=GAP_MIN)
        if (stack & self.hung).volume > tol or (stack & self.gates[SLOT]).volume > tol:
            out.append(f"{CAPACITY} cards don't fit the magazine with {GAP_MIN} mm per side")

        # Cards leave anywhere across the magazine width (they have play).
        first = card_volume(FLOOR, CARD.t_max + EXIT_MIN, grow=CLEARANCE - 0.01, forward=OUT_D)
        if (first & body).volume > tol:
            out.append(f"a {CARD.t_max} mm card doesn't slide out of the body")

        reach = (CAV_Z + CARD.length / 2) - (OUT_D - THUMB_DEPTH)
        if reach < THUMB_REACH_MIN:
            out.append(f"thumb notch reaches only {reach:.1f} mm under the card (need {THUMB_REACH_MIN})")

        second = card_volume(FLOOR + CARD.t_min, CARD.t_min, forward=OUT_D)
        for slot, g in self.gates.items():
            name = gate_name(slot)
            if (g & body).volume > tol:
                out.append(f"{name} doesn't fit its grooves")
            # One card (thickest, plus margin) passes under the gate...
            if (first & g).volume > tol:
                out.append(f"{name}: a {CARD.t_max} mm card doesn't pass with {EXIT_MIN} mm to spare")
            # ...and the second of two thinnest cards is caught by it.
            caught = second & g
            overlap = caught.bounding_box().size.Y if caught.volume > tol else 0.0
            if overlap < BLOCK_MIN - 1e-6:
                out.append(f"{name} overlaps a second {CARD.t_min} mm card by only {overlap:.2f} mm "
                           f"(need {BLOCK_MIN}): it would dispense doubles")
            print(f"{name}: one {CARD.t_max} mm card clears by {slot - CARD.t_max:.2f}, "
                  f"two {CARD.t_min} mm caught by {overlap:.2f}")

        print(f"cards ({CARD.name}, {CARD.t_min}-{CARD.t_max} mm): holds {CAPACITY} "
              f"(~{int(STACK_H / CARD.t_min)} thin), thumb reach {reach:.1f} mm")
        return out

    # --- previews ----------------------------------------------------------

    @cached_property
    def stack(self) -> Part:
        """Cards for previews: a part-full stack with the bottom card half out."""
        n = CAPACITY // 2
        cards = [Pos(0, 0, CARD.length / 2) * card_volume(FLOOR, CARD.t_max)]
        cards += [card_volume(FLOOR + i * CARD.t_max, CARD.t_max) for i in range(1, n)]
        return Compound(cards)

    def preview(self):
        return super().preview() + [("gate", self.gates[SLOT], 1.0), ("cards", self.stack, 0.8)]

    def renders(self) -> list[Render]:
        parts = [p for _, p in self.parts] + [self.gates[SLOT]]
        return [
            Render("render.svg", [*parts, self.stack, self.board], direction=(1.0, 0.6, 1.4), up=(0, 1, 0)),
            Render("render_bottom.svg", [*parts, self.stack], direction=(0.8, -1.0, 1.3), up=(0, 1, 0)),
            Render("render_gate.svg", self.gate_insert, direction=(1.0, 0.7, 1.4), up=(0, 1, 0)),
            Render("render_section.svg", self.section, direction=(-1, 0, 0), up=(0, 1, 0), width_px=640),
        ]

    @cached_property
    def gate_insert(self) -> list[Part]:
        """Exploded: the gate lifted out of its grooves, arrow down."""
        lift = HEIGHT + 8
        g = Pos(0, lift, 0) * self.gates[SLOT]
        x, z = OUT_W / 2 + 8, FRONT + GATE_PLAY + GATE_T / 2
        down = arrow((x, lift + 30, z), (x, HEIGHT - 10, z), r=1.2)
        return [p for _, p in self.parts] + [g, down]

    @cached_property
    def section(self) -> list[Part]:
        """Thin slice at the centre (through the thumb notch), close-up of
        the exit: the bottom card on its way out under the gate, the next
        ones held back by it."""
        n = 6
        back = THUMB_DEPTH + 12  # behind the notch, so the floor shows
        clip = Pos(0, -1, OUT_D - back) * Box(1, FLOOR + n * CARD.t_max + 5, back + 20,
                                           align=(Align.MIN, Align.MIN, Align.MIN))
        out_by = 14.0
        cards = [Pos(0, 0, out_by) * card_volume(FLOOR, CARD.t_max)]
        cards += [card_volume(FLOOR + i * CARD.t_max, CARD.t_max) for i in range(1, n)]
        y_card = FLOOR + CARD.t_max / 2
        z_tip = CAV_Z + CARD.length / 2 + out_by
        push = arrow((0.5, -2.5, z_tip - 30), (0.5, -2.5, z_tip - 16), r=0.6)
        cut = [s & clip for s in [self.slot_test, self.gates[SLOT], *cards]]
        return [c for c in cut if c.volume > 0] + [push]


if __name__ == "__main__":
    RfidDispenser.main()
