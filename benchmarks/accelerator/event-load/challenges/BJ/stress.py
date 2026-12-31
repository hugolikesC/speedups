"""Exact occupancy examples with narrow spikes and widely separated loads."""


def cases():
    h = 10**15
    m = 1_000_000
    mid = h // 2

    handoff = ((3, 7, -m), (0, 3, m), (2, 4, 1-m), (3, 3, m))
    notch = ((2, 7, m), (4, 5, -1), (1, 8, -m), (4, 5, m), (0, 9, 0))

    # The two one-tick peaks differ by 2**32. Each record stays in range.
    peak = 1 << 31
    copies, remainder = divmod(peak, m)
    twins = ((h-1, h, m), (0, 1, -m))*copies
    twins += ((h-1, h, remainder), (0, 1, -remainder))

    # Lift the negative plateau for two ticks, leaving distinct deficits.
    debt = ((0, h, -m), (mid, mid+2, m))*73
    debt += ((mid+1, mid+2, -2), (mid, mid+1, -1))

    # Each two-part positive interval offsets one continuous negative.
    phantom = [(0, 130, 1)]
    for t in range(1, 130):
        phantom.extend(((t, 130, m), (0, t, m), (0, 130, -m)))

    # At depth d the level is (d-65)*stride+7. Each depth occurs on both
    # slopes, apart from the single central tick at depth 129.
    stride = 1 << 19
    ladder = tuple((i, 257-i, stride) for i in range(128, -1, -1))
    ladder += ((0, 257, -stride),)*65 + ((0, 257, 7),)
    steps = tuple((j*stride+7, 2) for j in range(-64, 64)) + ((64*stride+7, 1),)

    # One-unit changes at both ends and a three-tick dip at the centre.
    neighbors = ((mid, mid+2, -m), (h-1, h, 1), (0, h, m),
                 (0, 1, -1), (mid+1, mid+3, -m))

    # Alternate signs on separated intervals of length 1, 2, 4, ..., 2**48.
    islands = tuple((2 << i, 3 << i, m if i % 2 == 0 else -m)
                    for i in range(48, -1, -1))
    positive = (4**25 - 1) // 3
    negative = 2 * (4**24 - 1) // 3

    return (
        ("handoff", 7, handoff, ((1-2*m, 1), (-m, 3), (1, 1), (m, 2))),
        ("notch", 9, notch, ((-m, 2), (0, 6), (m-1, 1))),
        ("twins", h, twins, ((-peak, 1), (0, h-2), (peak, 1))),
        ("debt", h, debt, ((-73*m, h-2), (-2, 1), (-1, 1))),
        ("phantom", 130, tuple(phantom), ((1, 130),)),
        ("ladder", 257, ladder, steps),
        ("neighbors", h, neighbors, ((-m, 1), (0, 2), (m-1, 1), (m, h-5), (m+1, 1))),
        ("islands", h, islands, ((-m, negative), (0, h-positive-negative), (m, positive))),
    )
