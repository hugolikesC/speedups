"""Eight exact workloads for parallel affine counter updates."""

from math import comb


def _upperlimit():
    # A pair of swaps adds 18,447 to both counters. Calibrate the last swap
    # so the higher count lands exactly on the signed maximum.
    top = 2**63 - 1
    pairs, rem = divmod(top - 12001, 18447)
    swap = ((0, 1, 12001), (1, 0, 6446))
    return "upperlimit", (rem + 5554, rem), (swap,), 2 * pairs + 1, (top, top - 1)


def _reversal():
    # Complete cycles move the two balances by -27,671 and +27,671.
    # The next swap crosses both signed limits before the rebate applies.
    edge = 2**63
    cycles, rem = divmod(edge - 550000, 27671)
    initial = (5 - 100000 - rem, rem - 9)
    steps = (
        ((0, 1, 750000), (1, 0, -950000)),
        ((1, 0, -200000), (0, 1, 500000)),
        ((0, 1, 422329), (1, 0, -522329)),
    )
    return "reversal", initial, steps, 3 * cycles + 2, (edge - 9, 5 - edge)


def _meter():
    # Each pair charges the two previous readings and the first offset.
    a, b, bill = 27, 63, -94
    step = ((0, 1, 0, 5), (1, 0, 0, 7), (1, 0, 1, 0))
    ticks = 10**15 - 1
    k = ticks // 2
    cost = bill + k * (a + b + 5) + 12 * k * (k - 1)
    expected = (b + 12 * k + 5, a + 12 * k + 7, cost + a + 12 * k)
    return "meter", (a, b, bill), (step,), ticks, expected


def _shipments():
    # Each pair changes the lane counts by 11 and 5. The next two
    # counters sum the old first lane and the old shipment count.
    a, b, count, load = 18, 23, 32, 125
    steps = (
        ((0, 1, 0, 0, 17), (1, 0, 0, 0, -3), (1, 0, 1, 0, 0), (0, 0, 1, 1, 0)),
        ((0, 1, 0, 0, 14), (1, 0, 0, 0, -12), (1, 0, 1, 0, 0), (0, 0, 1, 1, 0)),
    )
    ticks = 10**15
    k = ticks // 2
    growth = a + b + 17
    units = count + k * growth + 16 * comb(k, 2)
    total = load + k * (2 * count + a) + (2 * growth + 11) * comb(k, 2) + 32 * comb(k, 3)
    expected = (a + 11 * k, b + 5 * k, units, total)
    return "shipments", (a, b, count, load), steps, ticks, expected


def _trays():
    # Eight independent pairs exchange counters at all sixteen stations.
    initial = tuple((i + 3)**2 - 100 for i in range(16))
    steps = tuple(
        tuple(
            tuple(int(j == (i ^ 1)) for j in range(16))
            + ((1 if i % 2 == 0 else -1) * station * (i // 2 + 1),)
            for i in range(16)
        )
        for station in range(1, 17)
    )
    ticks = 10**15 - 1
    # Each adjacent pair of stations adds the lane number to the left
    # balance and subtracts it from the right. One more swap remains.
    pairs = ticks // 2
    shift = ticks % 16 - pairs
    expected = tuple(
        value
        for lane in range(1, 9)
        for value in (initial[2 * lane - 1] + lane * shift,
                      initial[2 * lane - 2] - lane * shift)
    )
    return "trays", initial, steps, ticks, expected


def _packing():
    # Pack four base-million counters, unpack, then exchange the end
    # counters with a correction. The exchange is its own inverse.
    base = 1000000
    initial = (41, 172, 903, 29)

    def add_digit(index, multiplier):
        return tuple(
            tuple(multiplier if i == index and j == index + 1 else int(i == j)
                  for j in range(4)) + (0,)
            for i in range(4)
        )

    steps = (
        add_digit(2, base), add_digit(1, base), add_digit(0, base),
        add_digit(0, -base), add_digit(1, -base), add_digit(2, -base),
        ((0, 0, 0, 1, 11), (0, 1, 0, 0, 0), (0, 0, 1, 0, 0), (1, 0, 0, 0, -11)),
    )
    ticks = 7 * (2 * 10**13 + 1) + 3
    a, b, c, d = initial
    low, high = d + 11, a - 11
    expected = (low + b * base + c * base**2 + high * base**3,
                b + c * base + high * base**2, c + high * base, high)
    return "packing", initial, steps, ticks, expected


def cases():
    handoff = ("handoff", (71, -29), (((0, 1, 6), (1, 0, -4)),), 1, (-23, 67))
    # First full cycle ends at (44, 13, 0). The next step gives
    # (16, 43, 31), then the credit is applied to both old balances.
    relabel = (
        "relabel", (14, 39, -6),
        (
            ((0, 1, 0, 3), (1, 0, 0, -1), (1, -1, 1, 0)),
            ((1, 0, 1, 0), (0, 1, -1, 0), (0, 0, 0, 5)),
            ((0, 1, 0, 0), (1, 0, 0, 2), (0, 0, 0, 0)),
        ),
        5, (47, 12, 5),
    )
    return (handoff, relabel, _upperlimit(), _reversal(), _meter(),
            _shipments(), _trays(), _packing())
