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
# owner. Thickness: numista, not measured, and too high: a real roll of 50
# fits in 90 mm (owner), these give up to 104.5.
RSD = (
    Coin("1", 20.0, 2.00, 4.3),
    Coin("2", 22.0, 1.96, 5.05),
    Coin("5", 24.0, 1.85, 5.78),
    Coin("10", 26.0, 2.06, 7.77),
    Coin("20", 28.0, 2.09, 9.0),
)
