"""Jumper-wire comb: holds N Dupont jumper wires side by side at 2.54 mm.

Each wire snaps into a round pocket through a narrower mouth, with a flared
lead-in at the top edge. The wires run through the comb, keeping a ribbon of
loose jumpers flat at a fixed pitch. Geometry in cadlib/jumper_comb.py.

Main part: N wires (``--n``); extra parts: one comb for each of SIZES.
"""

from build123d import Part

from cadlib.jumper_comb import JumperComb
from cadlib.project import CheckFailed, Project, Render

N = 8  # wires on the main part
SIZES = (3, 4, 5, 6)  # bundled set, exported as extra parts
COMB = JumperComb(n=N)  # every other parameter: cadlib's defaults


class JumperCombProject(Project):
    def __init__(self, n: int = N):
        self.comb = JumperComb(**{**COMB.__dict__, "n": n})

    @classmethod
    def add_arguments(cls, parser):
        parser.add_argument("--n", type=int, default=N, help="wires on the main part")

    @classmethod
    def from_args(cls, args):
        return cls(args.n)

    def sized(self, n: int) -> JumperComb:
        return JumperComb(**{**self.comb.__dict__, "n": n})

    def build(self) -> Part:
        return self.comb.part()

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        return [(f"n{n}", self.sized(n).part(), 1) for n in SIZES]

    def renders(self) -> list[Render]:
        return [Render("render.svg", self.sized(6).part()),
                Render("render_front.svg", self.part, direction=(0, 0, 1), up=(0, 1, 0), width_px=640)]

    def check(self) -> None:
        if problems := self.comb.problems():
            raise CheckFailed("; ".join(problems))


if __name__ == "__main__":
    JumperCombProject.main()
