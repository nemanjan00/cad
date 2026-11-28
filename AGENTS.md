# AGENTS.md

Context and rules for AI coding agents working in this repo.

## Ground rules

- **Everything lives in the repo.** Do not use agent-side memory. If
  something is worth remembering (a preference, a decision, a printer quirk),
  add it to this file or the README and commit it.
- **Make decisions with the owner.** The owner is learning build123d and wants to
  understand and choose the architecture. When there are real alternatives,
  explain the trade-offs and ask; don't silently pick a layout, framework or
  convention. Record decisions in the log below.
- Headless workflow: the owner uses **Vim over SSH**. No IDE integrations
  (no VS Code extensions, no Jupyter-only workflows). Previews go through an
  HTTP server.
- Reproducible: everything runs from `.venv` built from `requirements.txt`,
  so it can run in CI.
- **This repo is public** and released under CC0 (public domain). Never commit:
  - secrets, tokens, or private hostnames/IPs, including in comments, CI
    config and example commands
  - third-party files whose license is incompatible with CC0 or unclear:
    vendor STEP models, KiCad library 3D models, datasheet drawings. Reference
    them by URL, or fetch them at build time, and ask the owner first.
  - anything the owner hasn't explicitly marked as fine to publish (photos,
    device serials, client or work-related designs)

## Owner profile

- Hacker/tinkerer and DevOps engineer.
- Experienced at 3D *printing*, new to *designing*. Has used OpenSCAD; moved
  to build123d mainly for STEP support.
- Main use: cases for hardware hacking tools (owns many).
- Also learning KiCad; designs enclosures around their own PCBs.

## Manufacturing targets

### 3D printing: Bambu Lab X2D (dual nozzle)

- Materials: **PETG HF** (default), **TPU** (gaskets, bumpers, grips).
- Filament: AMS 2 Pro, plus AMS HT on the secondary nozzle.
- Planned: Y-splitter feeding the AMS HT bypass port, so TPU can run
  through the main nozzle.
- TODO (owner): build volume, nozzle sizes, and calibrated tolerances
  (press-fit, sliding fit, hole shrinkage) for PETG HF and TPU. Don't guess
  these; ask, or leave them as named parameters.

### CNC milling: JLCPCB

- Deliver as STEP. Respect JLC's CNC design rules (internal corner radii,
  minimum wall thickness); check their current guidelines and don't assume them.

### Acrylic laser cutting: local shop

- Front panels. Deliver as 2D DXF/SVG on the XY plane.

## Tooling decisions log

| Decision | Choice | Why |
|----------|--------|-----|
| License | CC0 1.0 | Most permissive possible: no conditions, no credit required. Unlike the Unlicense/WTFPL, CC0 falls back to an anything-goes license where rights can't be waived (EU) |
| CAD library | build123d | STEP import/export, real B-rep kernel (OCP); OpenSCAD lacked this |
| Python | 3.13, documented in README (no `.tool-versions`) | OCP has no 3.14 wheels |
| Dependency pinning | `requirements.in` → `uv pip compile` → `requirements.txt` | Hand-picked dependencies kept separate from the full pinned lock |
| Preview | `ocp_viewer` standalone HTTP server | One server that stays running; scripts push with `show()`; works over SSH port-forward; camera kept between updates |
| Re-run on save | `watchfiles` | Re-runs a script whenever its files change; works with any viewer |
| KiCad integration | `kicad-cli` only (system install, nothing in the venv) | `pcbnew` is tied to system Python 3.14 (OCP needs 3.13); `kicad-python` needs a running KiCad GUI, which doesn't work headless |

## Not decided yet

- Repo layout (where designs, shared parts/libraries and exports live).
- Whether generated exports (STEP/STL/DXF) are committed or built in CI.
- CI setup.
- Shared conventions: units (build123d default is mm), parameter style,
  tolerance constants.
