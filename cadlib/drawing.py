"""Dimensioned 2D drawings (plan/side views with measurements) as SVG.

``render.py`` makes pictures; this makes a drawing to check numbers
against: orthographic views laid out on one sheet, with linear dimensions,
angles and notes drawn in the view's own millimetres.

    sheet = Sheet()
    plan = sheet.view(part, direction=(0, 0, 1), up=(0, 1, 0), origin=(0, 0))
    plan.hdim((0, 0), (20, 0), offset=-4, text="20.0")
    side = sheet.view(part, direction=(0, -1, 0), up=(0, 0, 1), origin=(0, -12))
    sheet.write("projects/foo/drawing.svg")

A view maps model points through the same projection as its outline, so
dimensions are given in model coordinates: ``view.at(point3d)`` -> sheet
point. Annotation helpers take sheet points (``plan.at`` them first) or 2D
view coordinates, which are the model's (right, up) as seen in the view.
"""

import math
from dataclasses import dataclass, field
from pathlib import Path

from build123d import Shape, Vector

INK = "#282828"
CONSTRUCTION = "#c2410c"
DIM = "#1f5fbf"
HIDDEN = "#aaaaaa"


@dataclass
class View:
    """One orthographic view. ``origin`` shifts it on the sheet (mm)."""

    shape: Shape
    direction: tuple[float, float, float]
    up: tuple[float, float, float]
    origin: tuple[float, float]
    hidden: bool = False
    lines: list[list[tuple[float, float]]] = field(default_factory=list)
    hidden_lines: list[list[tuple[float, float]]] = field(default_factory=list)

    def __post_init__(self):
        d = Vector(*self.direction).normalized()
        self._up = (Vector(*self.up) - d * Vector(*self.up).dot(d)).normalized()
        self._right = self._up.cross(d)
        center = self.shape.bounding_box().center()
        visible, hidden = self.shape.project_to_viewport(center + d * 1000, viewport_up=self.up,
                                                         look_at=center)
        # Projected edges are orthographic, in a 2D frame centred on the
        # look-at point (x right, y up): shift them to where at() puts it.
        c = self.at(center)
        self.lines = self._polylines(visible, c)
        if self.hidden:
            self.hidden_lines = self._polylines(hidden, c)

    @staticmethod
    def _polylines(edges, c):
        out = []
        for e in edges:
            n = 1 if e.geom_type.name == "LINE" else 24
            out.append([((e @ (i / n)).X + c[0], (e @ (i / n)).Y + c[1]) for i in range(n + 1)])
        return out

    def at(self, p) -> tuple[float, float]:
        """Model point (3D) -> sheet point."""
        v = Vector(*p)
        return (v.dot(self._right) + self.origin[0], v.dot(self._up) + self.origin[1])


class Sheet:
    def __init__(self, text_h: float = 0.7, line_w: float = 0.05):
        self.views: list[View] = []
        self.marks: list[str] = []  # SVG elements, sheet coordinates (y up; flipped on write)
        self.text_h = text_h
        self.line_w = line_w
        self._pts: list[tuple[float, float]] = []

    def view(self, shape: Shape, direction, up, origin=(0.0, 0.0), hidden=False) -> View:
        v = View(shape, direction, up, origin, hidden)
        self.views.append(v)
        return v

    # --- annotations (sheet coordinates, mm, y up) --------------------------

    def polyline(self, pts, colour=DIM, w=None, dash=False):
        """Open polyline through sheet points; ``dash`` for construction lines."""
        self._pts += list(pts)
        style = ' stroke-dasharray="0.4 0.15 0.1 0.15"' if dash else ""
        d = " ".join(f"{x:.3f},{-y:.3f}" for x, y in pts)
        self.marks.append(f'<polyline points="{d}" fill="none" stroke="{colour}" '
                          f'stroke-width="{w or self.line_w:.3f}"{style}/>')

    def cross(self, p, size=None, colour=DIM):
        """Centre mark."""
        s = size or self.text_h * 0.6
        self.line((p[0] - s, p[1]), (p[0] + s, p[1]), colour)
        self.line((p[0], p[1] - s), (p[0], p[1] + s), colour)

    def line(self, a, b, colour=DIM, w=None, dash=False):
        self._pts += [a, b]
        style = ' stroke-dasharray="0.3 0.2"' if dash else ""
        self.marks.append(f'<line x1="{a[0]:.3f}" y1="{-a[1]:.3f}" x2="{b[0]:.3f}" y2="{-b[1]:.3f}" '
                          f'stroke="{colour}" stroke-width="{w or self.line_w:.3f}"{style}/>')

    def _arrow(self, tip, frm):
        dx, dy = tip[0] - frm[0], tip[1] - frm[1]
        n = math.hypot(dx, dy) or 1
        ux, uy = dx / n, dy / n
        s = self.text_h * 0.55
        a = (tip[0] - ux * s - uy * s * 0.3, tip[1] - uy * s + ux * s * 0.3)
        b = (tip[0] - ux * s + uy * s * 0.3, tip[1] - uy * s - ux * s * 0.3)
        self.marks.append(f'<polygon points="{tip[0]:.3f},{-tip[1]:.3f} {a[0]:.3f},{-a[1]:.3f} '
                          f'{b[0]:.3f},{-b[1]:.3f}" fill="{DIM}"/>')

    def text(self, p, s, anchor="middle", rotate=0.0, colour=DIM, size=None):
        h = size or self.text_h
        self._pts += [(p[0] - len(s) * h * 0.3, p[1] - h), (p[0] + len(s) * h * 0.3, p[1] + h)]
        rot = f' transform="rotate({-rotate:.2f} {p[0]:.3f} {-p[1]:.3f})"' if rotate else ""
        self.marks.append(f'<text x="{p[0]:.3f}" y="{-p[1]:.3f}" font-size="{h:.3f}" '
                          f'font-family="sans-serif" fill="{colour}" text-anchor="{anchor}"{rot}>{s}</text>')

    def dim(self, a, b, offset: float, text: str, vertical: bool = False, text_side: float = 1.0):
        """Linear dimension between sheet points a and b, measured along x
        (or y if ``vertical``), its line ``offset`` mm from ``a`` (signed,
        perpendicular). Arrows point outward if the text doesn't fit."""
        g = self.text_h * 0.4  # extension-line gap and overshoot
        if not vertical:
            y = a[1] + offset
            sgn = 1 if offset >= 0 else -1
            for p in (a, b):
                self.line((p[0], p[1] + sgn * g), (p[0], y + sgn * g))
            p1, p2 = (a[0], y), (b[0], y)
            mid = ((a[0] + b[0]) / 2, y + self.text_h * 0.3 if text_side > 0 else y - self.text_h * 1.1)
            rot = 0.0
        else:
            x = a[0] + offset
            sgn = 1 if offset >= 0 else -1
            for p in (a, b):
                self.line((p[0] + sgn * g, p[1]), (x + sgn * g, p[1]))
            p1, p2 = (x, a[1]), (x, b[1])
            mid = (x - self.text_h * 0.3 if text_side > 0 else x + self.text_h * 1.1, (a[1] + b[1]) / 2)
            rot = 90.0
        length = math.dist(p1, p2)
        if length > len(text) * self.text_h * 0.6 + 2 * self.text_h:
            self.line(p1, p2)
            self._arrow(p1, p2)
            self._arrow(p2, p1)
        else:  # short: arrows from outside, pointing in
            ux, uy = ((p2[0] - p1[0]) / length, (p2[1] - p1[1]) / length) if length else (1, 0)
            s = self.text_h * 1.5
            o1, o2 = (p1[0] - ux * s, p1[1] - uy * s), (p2[0] + ux * s, p2[1] + uy * s)
            self.line(o1, p1)
            self.line(o2, p2)
            self.line(p1, p2)
            self._arrow(p1, o1)
            self._arrow(p2, o2)
        self.text(mid, text, rotate=rot)

    def note(self, at, label_at, text: str, anchor="start"):
        """Leader from ``label_at`` to an arrow at ``at``."""
        self.line(label_at, at)
        self._arrow(at, label_at)
        dy = -self.text_h * 0.35
        dx = self.text_h * 0.3 * (1 if anchor == "start" else -1 if anchor == "end" else 0)
        self.text((label_at[0] + dx, label_at[1] + dy), text, anchor=anchor)

    def angle(self, vertex, a1: float, a2: float, r: float, text: str):
        """Arc between directions a1 and a2 (degrees, CCW from +x) around ``vertex``."""
        pts = [(vertex[0] + r * math.cos(math.radians(a1 + (a2 - a1) * i / 16)),
                vertex[1] + r * math.sin(math.radians(a1 + (a2 - a1) * i / 16))) for i in range(17)]
        for p, q in zip(pts, pts[1:]):
            self.line(p, q)
        m = math.radians((a1 + a2) / 2)
        self.text((vertex[0] + (r + self.text_h) * math.cos(m),
                   vertex[1] + (r + self.text_h) * math.sin(m) - self.text_h * 0.35), text)

    def title(self, p, s):
        self.text(p, s, anchor="start", colour=INK, size=self.text_h * 1.2)

    # --- output -------------------------------------------------------------

    def write(self, path: str | Path, px_per_mm: float = 24.0) -> None:
        body = []
        pts = list(self._pts)
        for v in self.views:
            for lines, colour, w, dash in ((v.lines, INK, self.line_w * 1.6, False),
                                           (v.hidden_lines, HIDDEN, self.line_w, True)):
                for pl in lines:
                    pts += pl
                    d = " ".join(f"{x:.3f},{-y:.3f}" for x, y in pl)
                    style = ' stroke-dasharray="0.2 0.15"' if dash else ""
                    body.append(f'<polyline points="{d}" fill="none" stroke="{colour}" '
                                f'stroke-width="{w:.3f}" stroke-linecap="round"{style}/>')
        m = 1.5
        x0, x1 = min(p[0] for p in pts) - m, max(p[0] for p in pts) + m
        y0, y1 = min(p[1] for p in pts) - m, max(p[1] for p in pts) + m
        w, h = x1 - x0, y1 - y0
        svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(w * px_per_mm)}" '
               f'height="{round(h * px_per_mm)}" viewBox="{x0:.3f} {-y1:.3f} {w:.3f} {h:.3f}">',
               f'  <rect x="{x0:.3f}" y="{-y1:.3f}" width="{w:.3f}" height="{h:.3f}" fill="white"/>']
        svg += ["  " + s for s in body + self.marks]
        svg.append("</svg>\n")
        Path(path).write_text("\n".join(svg), encoding="utf-8")
