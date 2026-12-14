"""Door plate: a number and one or more names, raised on a flat plate.

The plate is printed back down in one colour; the raised border, number,
divider and names in a second (filament swap or second nozzle). The back
stays flat for double-sided tape: no screw holes.

Laid out in the plate's frame: centre at the origin, back on z=0, +Y up as
the plate hangs. The number fills a column on the left, a divider line,
then the names stacked and centred in the rest. Names shrink to fit their
column, down to NAME_H_MIN.
"""

from functools import cached_property

from build123d import *

from cadlib import fonts
from cadlib.project import CheckFailed, Project, Render

# --- Content -----------------------------------------------------------------
NUMBER = "8"
NAMES = ("nemanjan00",)  # one per line, top to bottom. --names

# --- Plate -------------------------------------------------------------------
WIDTH = 150.0
HEIGHT = 70.0
THICK = 4.0
CORNER_R = 6.0

# --- Relief (second colour) --------------------------------------------------
RELIEF_H = 1.2  # raised above the plate: 6 layers at 0.2
BORDER_INSET = 3.0  # from the plate edge to the border line
BORDER_W = 2.0  # border and divider line width
FONT = ("Noto Sans", "Bold")
NUMBER_H = 40.0  # font size
NUMBER_COL = 40.0  # width of the number's column, left of the divider
NAME_H = 11.0  # font size; a long name shrinks to fit, down to NAME_H_MIN
NAME_H_MIN = 6.0
LINE_PITCH = 1.5  # name line spacing, in font sizes
MARGIN = 3.0  # clear space inside the border, and either side of the divider
DIVIDER_GAP = 5.0  # divider stops this far from the border, top and bottom

# --- Colours (3MF preview; the slicer assigns real filaments) ----------------
PLATE_COLOUR = (0.95, 0.95, 0.95)
RELIEF_COLOUR = (0.1, 0.1, 0.1)

# --- Derived -----------------------------------------------------------------
INNER = BORDER_INSET + BORDER_W + MARGIN  # plate edge to the text area
LEFT, RIGHT = -WIDTH / 2 + INNER, WIDTH / 2 - INNER
TOP = HEIGHT / 2 - INNER
DIVIDER_X = LEFT + NUMBER_COL + BORDER_W / 2
NAMES_L = DIVIDER_X + BORDER_W / 2 + MARGIN  # names column, left edge


def text(s: str, size: float) -> Sketch:
    return Text(s, size, font_path=fonts.path(*FONT))


def rounded(w: float, h: float, r: float) -> Sketch:
    return RectangleRounded(w, h, r)


class DoorPlate(Project):
    """Door plate: number and names raised on a flat plate, two colours."""

    def __init__(self, number: str = NUMBER, names: tuple[str, ...] = NAMES):
        self.number = number
        self.names = tuple(n.strip() for n in names if n.strip())

    @classmethod
    def add_arguments(cls, parser):
        parser.add_argument("--number", default=NUMBER, help="number on the left")
        parser.add_argument("--names", nargs="+", default=list(NAMES), metavar="NAME",
                            help="names, one per line, top to bottom")

    @classmethod
    def from_args(cls, args):
        return cls(args.number, tuple(args.names))

    # --- geometry ----------------------------------------------------------

    @cached_property
    def plate(self) -> Part:
        return extrude(rounded(WIDTH, HEIGHT, CORNER_R), THICK)

    @cached_property
    def name_size(self) -> float:
        """Largest font size up to NAME_H at which every name fits its column."""
        room = RIGHT - NAMES_L
        widest = max(text(n, NAME_H).bounding_box().size.X for n in self.names)
        return max(NAME_H_MIN, min(NAME_H, NAME_H * room / widest))

    @cached_property
    def relief_sketch(self) -> Sketch:
        w, h, r = WIDTH - 2 * BORDER_INSET, HEIGHT - 2 * BORDER_INSET, CORNER_R - BORDER_INSET
        border = rounded(w, h, r) - rounded(w - 2 * BORDER_W, h - 2 * BORDER_W, r - BORDER_W)
        divider = Pos(DIVIDER_X, 0) * Rectangle(BORDER_W, 2 * (TOP + MARGIN - DIVIDER_GAP))
        number = Pos(LEFT + NUMBER_COL / 2, 0) * text(self.number, NUMBER_H)
        pitch = self.name_size * LINE_PITCH
        names = [Pos((NAMES_L + RIGHT) / 2, (len(self.names) - 1) / 2 * pitch - i * pitch)
                 * text(n, self.name_size) for i, n in enumerate(self.names)]
        for s in [divider, number, *names]:
            border += s
        return border

    @cached_property
    def relief(self) -> Part:
        return Pos(0, 0, THICK) * extrude(self.relief_sketch, RELIEF_H)

    def build(self) -> Part:
        return self.plate + self.relief

    def colours(self):
        return [("plate", self.plate, PLATE_COLOUR), ("relief", self.relief, RELIEF_COLOUR)]

    # --- checks ------------------------------------------------------------

    def check(self) -> None:
        problems = []
        if not self.names:
            problems.append("no names")
        # Text must stay inside its column, clear of the border and divider.
        num = text(self.number, NUMBER_H).bounding_box().size
        if num.X > NUMBER_COL:
            problems.append(f"number {self.number!r} is {num.X:.0f} mm wide, column {NUMBER_COL:.0f}")
        if num.Y > 2 * TOP:
            problems.append(f"number {self.number!r} is {num.Y:.0f} mm tall, room {2 * TOP:.0f}")
        room = RIGHT - NAMES_L
        for n in self.names:
            w = text(n, self.name_size).bounding_box().size.X
            if w > room + 1e-6:
                problems.append(f"name {n!r} too long: {w:.0f} mm at {NAME_H_MIN} mm, room {room:.0f} mm")
        pitch = self.name_size * LINE_PITCH
        block = (len(self.names) - 1) * pitch + self.name_size
        if block > 2 * TOP:
            problems.append(f"{len(self.names)} names need {block:.0f} mm, room {2 * TOP:.0f} mm")
        # Nothing of the relief overhangs the plate.
        bb = self.relief.bounding_box()
        if bb.min.X < -WIDTH / 2 or bb.max.X > WIDTH / 2 or bb.min.Y < -HEIGHT / 2 or bb.max.Y > HEIGHT / 2:
            problems.append("relief runs off the plate")
        print(f"plate {WIDTH:.0f} x {HEIGHT:.0f} x {THICK + RELIEF_H:.1f} mm, "
              f"names at {self.name_size:.1f} mm ({len(self.names)} line(s))")
        if problems:
            raise CheckFailed("; ".join(problems))

    # --- previews ----------------------------------------------------------

    def preview(self):
        return [("plate", self.plate, 1.0), ("relief", self.relief, 1.0)]

    def renders(self) -> list[Render]:
        return [
            Render("render.svg", self.part, direction=(0, 0, 1), up=(0, 1, 0), width_px=640),
            Render("render_iso.svg", self.part),
        ]


if __name__ == "__main__":
    DoorPlate.main()
