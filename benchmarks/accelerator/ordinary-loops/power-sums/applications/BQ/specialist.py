"""Sum the ninth powers of evenly spaced, shifted sample times.

For spacing s put d = s**2 and t = x*(x-s). Take the polynomial

    F(x) = t**2 * (t-d) * (2*t**2 - 3*d*(t-d)).

At x+s and x the respective values of t are x**2 + s*x and x**2 - s*x.
Expanding their polynomial difference gives F(x+s) - F(x) = 20*s*x**9.
Summing cancels every interior boundary. Divide only the final difference,
which is exact even when x is negative or is not a multiple of s.

The generator sets stop = first + n*spacing. Even at n = 10**13 the two
shifted boundaries have magnitude below 10**15. The number of integer
operations is fixed and no sample array is needed.
"""


def total(first, stop, spacing, shift=0):
    left = first + shift
    right = stop + shift
    a = left * (left - spacing)
    b = right * (right - spacing)
    if a == b:  # Empty capture or samples symmetric about zero.
        return 0

    d = spacing * spacing
    a2 = a * a
    b2 = b * b
    u = a - d
    v = b - d
    scale = 3 * d
    start_value = a2 * u * (2 * a2 - scale * u)
    stop_value = b2 * v * (2 * b2 - scale * v)
    return (stop_value - start_value) // (20 * spacing)
