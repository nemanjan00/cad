"""Coin dimensions, shared by the coin projects (tray, sorter).

    from cadlib.coins import RSD
    for c in RSD: print(c.label, c.dia)
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Coin:
    label: str
    dia: float
    thick: float  # for capacities and sample coins in renders
    weight: float


# Serbian dinar, current series, smallest first. Diameters and weights:
# owner. Thickness: owner's table (approximate; the upper end of a range).
RSD = (
    Coin("1", 20.0, 1.90, 4.20),
    Coin("2", 22.0, 2.00, 5.05),
    Coin("5", 24.0, 2.00, 5.78),
    Coin("10", 26.0, 2.10, 7.77),
    Coin("20", 28.0, 2.10, 9.0),
)
