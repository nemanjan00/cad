"""Compare the case-interior model with Panaro's 2D drawing, automatically.

    python projects/case_insert/drawing_check.py [--pdf PATH]

Needs MAX300_2D_Draw.pdf from Panaro's product page in ref/case_insert/
(gitignored: Panaro's drawing isn't ours to publish), or a path via --pdf.
It is pinned by hash, then the model is checked three ways:

- Section A-A (page 1, vector): the base's inner surface, length-wise
- Section B-B (page 1, vector): the same, width-wise
- Base inner view (page 2, a ~160 dpi raster): the floor and corner outlines
  seen from above

Sections: rays cast from inside the cavity find the first drawn line on
the inside surface (walls, floor-wall transition, floor). That line is the
narrowest drawn outline, including thin "seen beyond the cut" lines. The
check is one-sided: the model may stick out of the drawn cavity by at most
SECTION_TOL (that would be a false fit) but may stay inside it by up to
SECTION_SLACK (wasted space); every reference point must also be within
SECTION_SLACK of the model, so no drawn feature is missing.

Plan view: every outline edge of the model, seen from above, must find a
drawn line along its outward normal - at most PLAN_OUT outside it, PLAN_IN
inside it, PLAN_P95 for nearly all of it. The corner cutoff seams (they run
along the normal) by plain distance to the nearest drawn line.

Writes labelled overlays (drawing grey/black, reference hits green, model
red) to build/case_insert/drawing_check/ and exits 1 if anything is out
of tolerance.
"""

import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
import case_insert as ci  # noqa: E402
from cadlib.mesh import section_edges  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
PDF_URL = "https://cdn.mburger.cloud/353857/MAX300_2D_Draw.pdf"
PDF_SHA256 = "545f19acc40f752b2da8eb2573ee69dd88c5c8f93047de80ba94ef85fcacb536"
PDF = REPO / "ref" / "case_insert" / "MAX300_2D_Draw.pdf"
OUT = REPO / "build" / "case_insert" / "drawing_check"

SECTION_TOL = 0.3  # mm the model may stick out of the drawn cavity (lines exact to ~0.1)
# mm the model may stay inside it: the model's walls are straight and
# symmetric, the drawn ones bow; worst is B-B's front wall near the floor, 1.15
SECTION_SLACK = 1.2
PLAN_OUT = 0.7  # mm the model may stick out past a drawn line: ~1 px of the 0.63 mm/px raster
PLAN_IN = 2.0  # mm it may stay inside one: the walls bow ~1 mm out, plus a pixel or two
PLAN_P95 = 1.3  # mm, |offset| for nearly all of every edge: ~2 px

# Page 1 is drawn at 0.566 pt/mm: the 296, 286, 300 and 304 dimensions of
# section A-A measure 0.5660, 0.5653, 0.5666 and 0.5657 between their
# extension lines.
P1_SCALE = 0.566
# Regions of page 1 (pt) holding each section's base, and a point inside it.
AA_BOX, AA_INSIDE = (165, 570, 365, 632), (264.2, 600)
BB_BOX, BB_INSIDE = (425, 305, 492, 475), (465, 389.7)
WALL_END = ci.WALL_H  # the base wall ends here, the seal area starts

# Page 2's base inner view: a raster (the PDF's only image on page 2).
# Centre = the drawing's centre lines; scale from the 286, 209, 296 and 219
# outlines (0.633, 0.632, 0.631, 0.631 mm/px).
P2_CENTRE, P2_SCALE = (708, 1627), 0.6327
P2_BOX = (420, 1380, 996, 1880)  # px, the base inner view's interior


# --- reference --------------------------------------------------------------

def fetch(path: Path) -> Path:
    if not path.exists():
        sys.exit(f"{path} missing: download it from {PDF_URL} (product page "
                 "panarocases.com/en/products/max300, '2D Draw') into ref/case_insert/")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != PDF_SHA256:
        sys.exit(f"{path.name} changed (sha256 {digest}): the calibration below is for the old drawing")
    return path


def page1_segments(pdf: Path) -> np.ndarray:
    """Black stroked geometry of page 1 as line segments (x0, y0, x1, y1), pt."""
    svg = OUT / "page1.svg"
    if not svg.exists():
        subprocess.run(["pdftocairo", "-svg", "-f", "1", "-l", "1", str(pdf), str(svg)], check=True)
    segs = []
    for m in re.finditer(r"<path ([^>]*)/>", svg.read_text()):
        attrs = m.group(1)
        if 'stroke="rgb(0%, 0%, 0%)"' not in attrs:
            continue
        d = re.search(r' d="([^"]*)"', attrs).group(1)
        t = re.search(r'transform="matrix\(([^)]*)\)"', attrs)
        a, b, c, dd, e, f = [float(v) for v in t.group(1).split(",")] if t else (1, 0, 0, 1, 0, 0)
        for poly in _polylines(d):
            p = np.array(poly)
            x, y = a * p[:, 0] + c * p[:, 1] + e, b * p[:, 0] + dd * p[:, 1] + f
            segs += [(x[i], y[i], x[i + 1], y[i + 1]) for i in range(len(x) - 1)]
    return np.array(segs)


def _polylines(d: str) -> list[list[tuple[float, float]]]:
    """SVG path data (M/L/C/Z, absolute) -> polylines; curves as 16 chords."""
    toks = re.findall(r"[MLCZ]|-?[\d.]+(?:e-?\d+)?", d)
    out, cur, i, cmd = [], [], 0, None
    while i < len(toks):
        if toks[i] in "MLCZ":
            cmd = toks[i]
            i += 1
            if cmd == "Z" and cur:
                cur.append(cur[0])
            continue
        if cmd == "M":
            if len(cur) > 1:
                out.append(cur)
            cur = [(float(toks[i]), float(toks[i + 1]))]
            i += 2
        elif cmd == "L":
            cur.append((float(toks[i]), float(toks[i + 1])))
            i += 2
        elif cmd == "C":
            p0 = np.array(cur[-1])
            p1, p2, p3 = (np.array((float(toks[i + 2 * k]), float(toks[i + 2 * k + 1]))) for k in range(3))
            i += 6
            for t in np.linspace(0, 1, 17)[1:]:
                cur.append(tuple((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3))
    if len(cur) > 1:
        out.append(cur)
    return out


def first_hits(segs: np.ndarray, origins: np.ndarray, dirs: np.ndarray) -> np.ndarray:
    """Nearest intersection of each ray with the segments (NaN if none)."""
    p, r = segs[:, :2], segs[:, 2:] - segs[:, :2]
    hits = np.full((len(origins), 2), np.nan)
    for k, (o, d) in enumerate(zip(origins, dirs)):
        den = d[0] * r[:, 1] - d[1] * r[:, 0]
        ok = np.abs(den) > 1e-12
        q = p[ok] - o
        t = (q[:, 0] * r[ok, 1] - q[:, 1] * r[ok, 0]) / den[ok]
        u = (q[:, 0] * d[1] - q[:, 1] * d[0]) / den[ok]
        t = t[(t > 1e-6) & (u >= 0) & (u <= 1)]
        if len(t):
            hits[k] = o + t.min() * d
    return hits


def _clip(segs: np.ndarray, box) -> np.ndarray:
    x0, y0, x1, y1 = box
    keep = ((np.minimum(segs[:, 0], segs[:, 2]) <= x1) & (np.maximum(segs[:, 0], segs[:, 2]) >= x0)
            & (np.minimum(segs[:, 1], segs[:, 3]) <= y1) & (np.maximum(segs[:, 1], segs[:, 3]) >= y0))
    return segs[keep]


def _cast(segs, inside, lines, fans):
    """Rays: (origins along a line, one direction) and (one origin, a fan)."""
    o, d = [], []
    for start, end, direction in lines:
        for s in np.linspace(0, 1, 600):
            o.append(np.array(start) + s * (np.array(end) - np.array(start)))
            d.append(np.array(direction, float))
    for origin, a0, a1 in fans:
        for a in np.radians(np.linspace(a0, a1, 400)):
            o.append(np.array(origin, float))
            d.append(np.array((np.cos(a), np.sin(a))))
    h = first_hits(segs, np.array(o), np.array(d))
    return h[~np.isnan(h[:, 0])]


def section_aa(segs: np.ndarray) -> tuple[np.ndarray, dict]:
    """A-A: base at the top of the view, floor up (small y), seam down."""
    s = _clip(segs, AA_BOX)
    ix, iy = AA_INSIDE
    floor_y = first_hits(s, np.array([[ix, iy]]), np.array([[0, -1.0]]))[0, 1]
    zl = [floor_y + 6 * P1_SCALE, floor_y + WALL_END * P1_SCALE]
    hits = _cast(s, AA_INSIDE, [
        ((ix, zl[0]), (ix, zl[1]), (-1, 0)), ((ix, zl[0]), (ix, zl[1]), (1, 0)),  # walls
        ((ix - 82, iy), (ix + 82, iy), (0, -1)),  # floor
    ], [((ix - 70, floor_y + 12), 180, 270), ((ix + 70, floor_y + 12), 270, 360)])  # floor corners
    mid = first_hits(s, np.array([[ix, iy]] * 2), np.array([[-1, 0], [1, 0.0]]))
    cx = mid[:, 0].mean()
    pts = np.c_[(hits[:, 0] - cx) / P1_SCALE, (hits[:, 1] - floor_y) / P1_SCALE]
    return pts[pts[:, 1] <= WALL_END], {"floor_y": floor_y, "cx": cx}


def section_bb(segs: np.ndarray) -> tuple[np.ndarray, dict]:
    """B-B: base on the left of the view, floor left (small x), seam right."""
    s = _clip(segs, BB_BOX)
    ix, iy = BB_INSIDE
    floor_x = first_hits(s, np.array([[ix, iy]]), np.array([[-1, 0.0]]))[0, 0]
    zl = [floor_x + 6 * P1_SCALE, floor_x + WALL_END * P1_SCALE]
    hits = _cast(s, BB_INSIDE, [
        ((zl[0], iy), (zl[1], iy), (0, -1)), ((zl[0], iy), (zl[1], iy), (0, 1)),  # walls
        ((ix, iy - 55), (ix, iy + 55), (-1, 0)),  # floor
    ], [((floor_x + 12, iy - 45), 90, 270), ((floor_x + 12, iy + 45), 90, 270)])
    mid = first_hits(s, np.array([[ix, iy]] * 2), np.array([[0, -1], [0, 1.0]]))
    cy = mid[:, 1].mean()
    pts = np.c_[(hits[:, 1] - cy) / P1_SCALE, (hits[:, 0] - floor_x) / P1_SCALE]
    return pts[pts[:, 1] <= WALL_END], {"floor_x": floor_x, "cy": cy}


def page2_raster(pdf: Path) -> np.ndarray:
    png = OUT / "page2-000.png"
    if not png.exists():
        subprocess.run(["pdfimages", "-f", "2", "-l", "2", "-png", str(pdf), str(OUT / "page2")], check=True)
    return np.array(Image.open(png).convert("L"))


# --- model ------------------------------------------------------------------

def model_section(case, axis: int) -> np.ndarray:
    """The model's section through the centre: (horizontal, z) points, 0.05 mm apart."""
    pts = []
    for e in section_edges(case, axis, 0.0, extent=600):
        n = max(2, int(e.length / 0.05))
        for t in np.linspace(0, 1, n):
            p = e @ t
            pts.append(((p.X, p.Y, p.Z)[1 - axis], p.Z))
    pts = np.array(pts)
    return pts[pts[:, 1] < WALL_END - 0.01]  # not the seam where the wall meets the seal area


def model_plan(case) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The cavity's edges seen from above, 0.1 mm apart: points (x, y), the
    outward normal in the plan, and whether the point is on a seam (an edge
    that climbs: the corner cutoff lines) rather than an outline."""
    pts, normals, seam = [], [], []
    for e in case.edges():
        a, b = e @ 0, e @ 1
        if (e @ 0.5).Z > WALL_END + 0.1 or (abs(a.Z - b.Z) > 0.5 and max(a.Z, b.Z) > ci.FLOOR_RISE + 0.1):
            continue  # above the wall, or a smooth wall's tangent seam (not drawn)
        climbs = abs(a.Z - b.Z) > 0.5
        for t in np.linspace(0, 1, max(2, int(e.length / 0.1))):
            p, tan = e @ t, e % t
            n = np.array([tan.Y, -tan.X])
            n /= max(np.linalg.norm(n), 1e-9)
            if n @ [p.X, p.Y] < 0:
                n = -n
            pts.append((p.X, p.Y))
            normals.append(n)
            seam.append(climbs)
    return np.array(pts), np.array(normals), np.array(seam)


# --- comparison ---------------------------------------------------------------

def _profile_polygon(ref: np.ndarray, side: int) -> np.ndarray:
    """One side of the reference section as a closed polygon: the inner
    surface ordered by angle around a point inside the cavity, closed
    through the centre line."""
    pts = ref[np.sign(ref[:, 0]) == side]
    centre = np.array([0.0, WALL_END / 2])
    ang = np.arctan2(pts[:, 1] - centre[1], side * (pts[:, 0] - centre[0]))
    pts = pts[np.argsort(ang)]
    return np.vstack([[0, pts[0, 1]], pts, [0, WALL_END], [0, pts[0, 1]]])


def _inside(poly: np.ndarray, pts: np.ndarray) -> np.ndarray:
    x0, y0, x1, y1 = poly[:-1, 0], poly[:-1, 1], poly[1:, 0], poly[1:, 1]
    px, py = pts[:, :1], pts[:, 1:]
    cross = ((y0 > py) != (y1 > py)) & (px < (x1 - x0) * (py - y0) / np.where(y1 == y0, 1e-12, y1 - y0) + x0)
    return cross.sum(axis=1) % 2 == 1


def _polyline_distance(poly: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """Distance from each point to the nearest segment of a polyline."""
    a, b = poly[:-1], poly[1:]
    ab = b - a
    out = np.empty(len(pts))
    for i in range(0, len(pts), 2000):
        p = pts[i:i + 2000, None, :]
        t = np.clip(((p - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0, 1)
        out[i:i + 2000] = np.linalg.norm(p - (a + t[..., None] * ab), axis=-1).min(axis=1)
    return out


def compare_section(name, ref, model) -> tuple[bool, list[str]]:
    """Signed per zone: the model may sit inside the drawn cavity by up to
    SECTION_SLACK (wasted space) but outside it by at most SECTION_TOL (a
    false fit). Every reference point must also be within SECTION_SLACK of
    the model, so no drawn feature is missing."""
    d_ref = cKDTree(model).query(ref)[0]
    d_mod = np.zeros(len(model))
    outside = np.zeros(len(model), bool)
    for side in (-1, 1):
        m = np.sign(model[:, 0]) == side
        poly = _profile_polygon(ref, side)
        outside[m] = ~_inside(poly, model[m])
        d_mod[m] = _polyline_distance(poly[1:-2], model[m])  # the drawn surface only
    on_line = d_mod < 0.02  # on the boundary: neither side
    lines, ok = [], True
    for zone, lo, hi in (("walls", 8, np.inf), ("floor-wall", 0.3, 8), ("floor", -np.inf, 0.3)):
        mr = (ref[:, 1] > lo) & (ref[:, 1] <= hi)
        mm = (model[:, 1] > lo) & (model[:, 1] <= hi)
        out = d_mod[mm & outside & ~on_line]
        inn = d_mod[mm & ~outside]
        worst_out = out.max() if len(out) else 0.0
        worst_in = max(inn.max() if len(inn) else 0.0, d_ref[mr].max() if mr.any() else 0.0)
        good = worst_out <= SECTION_TOL and worst_in <= SECTION_SLACK
        ok &= bool(good)
        lines.append(f"  {name} {zone:10s} model outside drawing max {worst_out:4.2f}  "
                     f"inside max {worst_in:4.2f}  {'ok' if good else 'FAIL'}")
    return ok, lines


def compare_plan(raster, model, normals, seam) -> tuple[bool, list[str], np.ndarray]:
    """Outlines signed, like the sections: along each point's outward normal,
    the nearest drawn line; positive = the line is further out (the model is
    inside it), negative = the model sticks out past it. Seams (the corner
    cutoff lines run along the normal) by plain distance to a drawn line."""
    dark = raster < 140
    # 1 px lines drawn on the diagonal only touch at their corners, so a ray
    # crossing them diagonally can slip through: close them with a 4-connected
    # dilation for the search (offsets read ~0.5 px closer to zero).
    solid = ndimage.binary_dilation(dark, structure=ndimage.generate_binary_structure(2, 1))
    steps = np.arange(-2.5, 2.5001, P2_SCALE / 4)
    d = np.full(len(model), np.nan)
    for k in np.argsort(np.abs(steps), kind="stable"):
        q = model + steps[k] * normals
        px = np.round(P2_CENTRE[0] + q[:, 0] / P2_SCALE).astype(int)
        py = np.round(P2_CENTRE[1] - q[:, 1] / P2_SCALE).astype(int)
        hit = solid[py, px] & np.isnan(d)
        d[hit] = steps[k]
    dist = ndimage.distance_transform_edt(~dark) * P2_SCALE
    px = np.round(P2_CENTRE[0] + model[:, 0] / P2_SCALE).astype(int)
    py = np.round(P2_CENTRE[1] - model[:, 1] / P2_SCALE).astype(int)
    d[seam] = dist[py[seam], px[seam]]
    missing = int(np.isnan(d).sum())
    d = np.nan_to_num(d, nan=9.9)
    worst_out = max(0.0, -d.min())
    worst_in = max(0.0, d[~seam].max(initial=0))
    worst_seam = d[seam].max(initial=0)
    p95 = np.percentile(np.abs(d), 95)
    ok = worst_out <= PLAN_OUT and worst_in <= PLAN_IN and worst_seam <= PLAN_OUT and p95 <= PLAN_P95 and not missing
    return ok, [f"  plan view  outlines: model outside a drawn line max {worst_out:4.2f}, inside max {worst_in:4.2f}; "
                f"seams off a line max {worst_seam:4.2f}; p95 {p95:4.2f}; no line found {missing}  "
                f"{'ok' if ok else 'FAIL'}"], np.abs(d)


# --- overlays ---------------------------------------------------------------

def overlay_section(pdf, name, box, ref, model, to_page, dpi=900):
    x0, y0, x1, y1 = box
    k = dpi / 72
    stem = OUT / f"{name}_drawing"
    subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-r", str(dpi), "-x", str(int(x0 * k)), "-y", str(int(y0 * k)),
                    "-W", str(int((x1 - x0) * k)), "-H", str(int((y1 - y0) * k)), "-gray", "-png",
                    "-singlefile", str(pdf), str(stem)], check=True)
    im = Image.open(stem.with_suffix(".png")).convert("RGB")
    im = Image.blend(im, Image.new("RGB", im.size, "white"), 0.55)
    dr = ImageDraw.Draw(im)
    for pts, color in ((model, (220, 30, 30)), (ref, (20, 160, 40))):
        for x, y in to_page(pts):
            u, v = (x - x0) * k, (y - y0) * k
            dr.ellipse((u - 2, v - 2, u + 2, v + 2), fill=color)
    dr.text((10, 10), f"{name}: drawing (grey), reference hits (green), model (red)", fill=(0, 0, 0))
    im.save(OUT / f"{name}.png")


def overlay_plan(raster, model, d):
    x0, y0, x1, y1 = P2_BOX
    s = 4
    im = Image.fromarray(raster[y0:y1, x0:x1]).convert("RGB").resize(((x1 - x0) * s, (y1 - y0) * s), Image.NEAREST)
    im = Image.blend(im, Image.new("RGB", im.size, "white"), 0.55)
    dr = ImageDraw.Draw(im)
    for (x, y), dd in zip(model, d):
        u = (P2_CENTRE[0] + x / P2_SCALE - x0) * s
        v = (P2_CENTRE[1] - y / P2_SCALE - y0) * s
        dr.point((u, v), fill=(220, 30, 30) if dd <= PLAN_OUT else (255, 0, 255))
    dr.text((10, 10), "plan: drawing (grey), model edges (red; magenta = over 1 px off a drawn line)", fill=(0, 0, 0))
    im.save(OUT / "plan.png")
    for name, (cx, cy) in (("plan_corner_tl", (x0 + 16, y0 + 8)), ("plan_corner_br", (x1 - 96, y1 - 110))):
        u, v = (cx - x0) * s, (cy - y0) * s
        im.crop((u, v, u + 80 * s, v + 100 * s)).resize((80 * s * 2, 100 * s * 2), Image.NEAREST).save(OUT / f"{name}.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pdf", type=Path, default=PDF)
    pdf = fetch(parser.parse_args().pdf)
    OUT.mkdir(parents=True, exist_ok=True)
    segs = page1_segments(pdf)
    ci.CASE_GROW_L = ci.CASE_GROW_W = 0.0  # the drawing, without the owner's case correction
    case = ci.CaseInsert().case

    ok, report = True, []
    ref_aa, aa = section_aa(segs)
    mod_aa = model_section(case, 1)
    good, lines = compare_section("A-A", ref_aa, mod_aa)
    ok &= good
    report += lines
    overlay_section(pdf, "section_AA", AA_BOX, ref_aa, mod_aa,
                    lambda p: np.c_[aa["cx"] + p[:, 0] * P1_SCALE, aa["floor_y"] + p[:, 1] * P1_SCALE])

    ref_bb, bb = section_bb(segs)
    mod_bb = model_section(case, 0)
    good, lines = compare_section("B-B", ref_bb, mod_bb)
    ok &= good
    report += lines
    overlay_section(pdf, "section_BB", BB_BOX, ref_bb, mod_bb,
                    lambda p: np.c_[bb["floor_x"] + p[:, 1] * P1_SCALE, bb["cy"] + p[:, 0] * P1_SCALE])

    raster = page2_raster(pdf)
    plan, normals, seam = model_plan(case)
    good, lines, d = compare_plan(raster, plan, normals, seam)
    ok &= good
    report += lines
    overlay_plan(raster, plan, d)

    print("\n".join(report))
    print(f"overlays in {OUT.relative_to(REPO)}/")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
