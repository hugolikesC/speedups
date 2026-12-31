"""One-tick distinctions between events spaced trillions of ticks apart."""


def cases():
    t = 10**12
    h = 1000*t

    # A one-tick overlap and a one-tick gap have different middle levels.
    seam = ("seam", 2*t, ((t, 2*t, -7), (0, t+1, 4)),
            ((-7, t-1), (-3, 1), (4, t)))
    gap = ("gap", 2*t+1, ((0, t, 4), (t+1, 2*t+1, -7)),
           ((-7, t), (0, 1), (4, t)))

    # In trillion-tick units the five slabs carry 0, 4, -4, 0, 0.
    tied = ((2*t, 4*t, 6), (t, 3*t, -2), (3*t, 4*t, -6),
            (2*t, 2*t, 10**6), (t, 2*t, 6), (2*t, 3*t, -8))
    knots = ("knots", 5*t, tied, ((-4, t), (0, 3*t), (4, t)))

    # Each three-tick pulse has opposite sign in the middle. Half of
    # the pulses reverse all signs. Similar endpoints share low bits.
    pulses = tuple((i*t-1, i*t+2, 11 if i%2 else -11) for i in range(1, 129))
    middle = tuple((i*t, i*t+1, -13 if i%2 else 13) for i in range(128, 0, -1))
    comb = ("comb", h, pulses+middle,
            ((-11, 128), (-2, 64), (0, h-384), (2, 64), (11, 128)))

    # One million units survive on both margins. The center overshoots
    # cancellation by a single unit and the integral exceeds signed int64.
    layers = ((10*t, h-10*t, -999999), (0, h, 10**6), (11*t, h-11*t, -2))
    carry = ("carry", h, layers, ((-1, 978*t), (1, 2*t), (10**6, 20*t)))

    stripes = tuple((10*i*t, 10*(i+1)*t, 2 if i%2 else -3)
                    for i in range(99, -1, -1))
    bands = ("bands", h, stripes + ((0, h, -2),), ((-5, h//2), (0, h//2)))

    # Two opposite copies of a three-slab pattern sit one tick to either
    # side of a regular trillion-tick grid.
    twin = ((6*t-1, 8*t-1, 5), (t+1, 3*t+1, 3),
            (5*t-1, 7*t-1, -3), (2*t+1, 4*t+1, -5))
    shift = ("shift", 9*t+37, twin,
             ((-5, t), (-3, t), (-2, t), (0, 3*t+37), (2, t), (3, t), (5, t)))

    # Opposing pairs disagree for just one tick at different ends.
    close = ((111*t, 803*t+1, 19), (56*t, 728*t, -37), (500*t, 500*t, -3),
             (111*t, 803*t, -19), (56*t+1, 728*t, 37))
    slivers = ("slivers", h, close, ((-37, 1), (0, h-2), (19, 1)))

    return seam, gap, knots, comb, carry, bands, shift, slivers
