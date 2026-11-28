"""Deterministic fonts for engraved text.

``Text(font="...")`` silently falls back to whatever font is installed when
the requested one is missing, which changes the geometry, the exports and
the renders. Resolve the font file explicitly and fail if it isn't there:

    Text("M3", 2.6, font_path=fonts.path("Noto Sans"))

Fonts aren't committed (Noto is OFL, the repo is CC0): install them
(``fonts-noto-core`` on Debian/Ubuntu, ``noto-fonts`` on Arch; the Docker
image has it).
"""

import shutil
import subprocess
from functools import cache

from cadlib import CadlibError

DEFAULT = "Noto Sans"


class FontNotFound(CadlibError):
    pass


@cache
def path(family: str = DEFAULT, style: str = "Regular") -> str:
    """Absolute path of the font file for ``family``/``style``, via fontconfig."""
    if shutil.which("fc-match") is None:
        raise FontNotFound("fc-match not found: install fontconfig")
    out = subprocess.run(
        ["fc-match", "-f", "%{file}\n%{family}\n%{style}", f"{family}:style={style}"],
        capture_output=True, text=True, check=True,
    ).stdout.split("\n")
    file, families, styles = (out + ["", "", ""])[:3]
    # fc-match always returns *something*; make sure it is what was asked for.
    if family not in families.split(",") or style not in styles.split(","):
        raise FontNotFound(f"font {family!r} {style!r} not installed (fontconfig offered "
                           f"{families!r} {styles!r} from {file})")
    return file
