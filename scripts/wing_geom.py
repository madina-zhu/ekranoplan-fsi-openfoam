"""Finite-span wing layout used by the calculation cases."""

CHORD = 1.0
SPAN = 1.20
TIP_GAP = 0.10
Y_MIN = TIP_GAP
Y_MAX = TIP_GAP + SPAN
DOMAIN_Y_MIN = 0.0
DOMAIN_Y_MAX = SPAN + 2.0 * TIP_GAP
MID_Y = 0.5 * (Y_MIN + Y_MAX)
AREF = CHORD * SPAN

# Debug mass scaled from the former 0.08 kg / 0.10 m section.
MASS = 0.08 * (SPAN / 0.10)
INERTIA = (
    0.0010 * (SPAN / 0.10),
    0.0067 * (SPAN / 0.10),
    0.0067 * (SPAN / 0.10),
)
