"""Geometric definition of an 89 mm windfall. x is the petiole to drip tip coordinate."""

from math import cos, exp, log1p, pi, sin, tau


def half(t):
    return max(
        0.000012,
        0.02184
        * (max(0.0, sin(pi * t)) ** 0.694)
        * (1.24 - t * 0.49)
        * (1.0 - 0.18 * exp(-(((t - 0.924) / 0.096) ** 2))),
    )


def axis(t):
    return 0.00275 * sin(pi * t) - 0.00104 * sin(tau * t)


def xy(t, b):
    k = t if b > 0 else 1.0 - t
    dent = (
        0.146 * exp(-(((k - 0.334) / 0.019) ** 2))
        + 0.055 * exp(-(((k - 0.407) / 0.007) ** 2))
        + 0.087 * exp(-(((k - 0.741) / 0.014) ** 2))
    )
    irregular = (
        1
        + 0.021 * sin(k * 36.12)
        + 0.012 * cos(k * 51.0)
        + 0.007 * cos(337 * k + 0.2)
        + 0.005 * cos(247 * k - 0.47)
        - dent
    )
    return ((t - 0.50) * 0.0896, axis(t) + b * half(t) * (1 + (irregular - 1) * abs(b) ** 2))


def xyh(t, b):
    x, y = xy(t, b)
    core = 0.000095 + 0.000315 * cos(2.61 * pi * t + 0.37) + 0.00151 * (1 - t) ** 14 + 0.00877 * t**12
    # One side is wetted, the other lifted along the stiffer lateral veins.
    fold = (0.52 + 0.42 * t) * abs(b) ** 1.71 * (0.00345 + 0.00259 * sin(17.9 * t + 1.06 * b))
    curl = (0.00129 * sin(t * 8.6 + 0.41) + 0.00151) * b
    flank = cos(t * 69.02 - 11.64 * abs(b) + 0.64 * sin(t * 31) + 0.211 * b) * 0.00019 * b * b
    rib = 0.000185 * (1.0 - t) * exp(-((b / 0.083) ** 2))
    h = core + (curl + fold + flank) * max(0.0, sin(pi * t)) ** 0.55 + rib
    h = 0.000062 + 0.000248 * log1p(exp((h - 0.000136) / 0.000248))
    return (x, y, h)


def texcoord(t, b):
    x, y = xy(t, b)
    return t, (y - axis(t)) / 0.051 + 0.5


def vein(j, side, u):
    d = 0.037 + j * 0.084 + 0.018 * side + 0.009 * sin(j * 3.15 + 1.96 * side)
    v = 0.913 * (u + 0.237 * u * (1.0 - u))
    w = (0.051 + 0.135 * sin(pi * d)) * (0.97 + 0.08 * cos(j * 41 + side * 0.761))
    x = d + w * (0.671 * u + 0.33 * u * u + 0.048 * sin(pi * u) + 0.011 * sin(tau * u * 2.0))
    return min(0.998, x), v * side
