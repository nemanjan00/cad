"""Printer/material fit adjustments.

All values are in mm and are added to a *diameter* (or across-flats width):
positive makes a cavity bigger. They apply on top of nominal ISO dimensions.

UNCALIBRATED: these are common FDM starting points, not measured values for
the X2D + PETG HF. Print projects/fastener_test and replace them with what fits.
"""

# Extra diameter for screw clearance holes (on top of ISO 273 fit).
CLEARANCE_HOLE = 0.2

# Extra diameter for socket head counterbores / countersink heads.
SCREW_HEAD = 0.4

# Extra across-flats width for hex nut pockets.
NUT_TRAP = 0.3

# Extra depth for counterbores and nut pockets so heads/nuts sit flush or below.
POCKET_DEPTH = 0.2

# Extra diameter for heat-set insert holes (on top of the vendor's hole size).
# Usually 0 or slightly negative: the insert needs plastic to melt into.
INSERT_HOLE = 0.0

# Extra depth below a heat-set insert for plastic it displaces while melting in.
INSERT_DEPTH = 1.0
