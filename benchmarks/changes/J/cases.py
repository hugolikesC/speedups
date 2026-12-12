"""Two exact numerical reports over invented, changing operational data."""
from random import Random


def cartons(item, read):
    """Minimum whole cartons needed to reach the shelf target."""
    stock = read("stock/" + item)
    target = read("target/" + item)
    if type(stock) is not int or type(target) is not int:
        return None
    gap = target - stock
    if gap <= 0:
        return 0
    due = read("due/" + item)
    if due is not None:
        if type(due) is not int or due < 0:
            return None
        gap -= due
        if gap <= 0:
            return 0
    size = read("override/" + item)
    if size is None:
        group = read("group/" + item)
        if type(group) is not str:
            return None
        size = read("pack/" + group)
    if type(size) is not int or size <= 0:
        return None
    return (gap + size - 1) // size


def yield_ppm(tray, read):
    """Probability of meeting a test quota, floored to parts per million."""
    need = read("need/" + tray)
    if type(need) is not int:
        return None
    if need <= 0:
        return 1_000_000
    pending = read("pending/" + tray)
    if type(pending) is not bytes or len(pending) > 24:
        return None
    n = len(pending)
    if need > n:
        return 0

    # Pack coefficients of the failure-count polynomial into integer digits.
    # No coefficient or sum of coefficients reaches 2**width - 1.
    width = 10 * n
    mask = (1 << (width * (n - need + 1))) - 1
    poly = 1
    for lot in pending:
        p = read("rate/" + str(lot))
        if type(p) is not int or not 0 <= p <= 1000:
            return None
        poly = (poly * p + ((poly * (1000 - p)) << width)) & mask
    favorable = poly % ((1 << width) - 1)
    return (favorable * 1_000_000) // (1000**n)


def _shelves(rng):
    items = [f"S{i:03}" for i in range(120)]
    groups = [f"G{i}" for i in range(10)]
    sizes = (4, 6, 8, 10, 12, 16)
    initial = {"pack/" + g: rng.choice(sizes) for g in groups}
    counts = {}
    for item in items:
        target = rng.randrange(24, 65)
        counts[item] = target + rng.randrange(-23, 24)
        initial["stock/" + item] = counts[item]
        initial["target/" + item] = target
        initial["group/" + item] = rng.choice(groups)
    frames = []
    # Four shifts. Most bins are rescanned during the busy middle of each.
    for shift in range(4):
        special = items[shift]
        pins = rng.sample(items, 5)
        for tick in range(16):
            delta = {}
            for item in rng.sample(items, 100 if 4 <= tick < 12 else 24):
                units = counts[item] - rng.randrange(5)
                if units < 8:
                    units += rng.randrange(26, 54)
                counts[item] = units
                delta["stock/" + item] = units
            for item in rng.sample(items, 5):
                delta["due/" + item] = rng.choice((None, None, 6, 12, 24))
            if tick == 5:
                delta["override/" + special] = "hold"
            if tick == 8:
                delta["override/" + special] = rng.choice(sizes)
            if tick == 13:
                delta["override/" + special] = None
            if tick == 15:
                delta["pack/" + rng.choice(groups)] = rng.choice(sizes)
            # Shift handover records counts without refreshing the display.
            requests = [] if tick == 15 else pins + items
            frames.append((delta, requests))
    return "j-cartons", cartons, initial, frames


def _trays(rng):
    trays = [f"T{i:02}" for i in range(18)]
    rates = [rng.randrange(735, 991) for _ in range(18)]
    initial = {"rate/" + str(i): p for i, p in enumerate(rates)}
    queues, needs = {}, {}

    def refill(i):
        # Two common suppliers and four local lots per line.
        start = 2 + 4 * (i % 4)
        lots = (0, 1, *range(start, start + 4))
        tray = trays[i]
        queues[tray] = bytes(rng.choice(lots) for _ in range(rng.randrange(17, 23)))
        needs[tray] = len(queues[tray]) - rng.randrange(2, 6)

    for i, tray in enumerate(trays):
        refill(i)
        initial["pending/" + tray] = queues[tray]
        initial["need/" + tray] = needs[tray]

    frames = []
    for tick in range(48):
        i = tick % len(trays)
        tray = trays[i]
        q, k = queues[tray], needs[tray]
        if k <= 0 or k > len(q):
            refill(i)
        else:
            # A test station releases a block of results in one edit.
            count = min(len(q), rng.randrange(7, 12))
            passed = sum(rng.randrange(1000) < rates[lot] for lot in q[:count])
            queues[tray] = q[count:]
            needs[tray] = k - passed
        delta = {"pending/" + tray: queues[tray], "need/" + tray: needs[tray]}
        if tick in (5, 28):
            # A supplier calibration is withdrawn for one reporting period.
            delta["rate/0"] = None
        if tick in (6, 29, 37):
            lot = 1 if tick == 37 else 0
            rates[lot] = rng.randrange(735, 991)
            delta["rate/" + str(lot)] = rates[lot]
        frames.append((delta, trays[:]))
    return "j-tray-yield", yield_ppm, initial, frames


def cases(seed):
    """Generate a shelf dashboard and a component testing dashboard."""
    rng = Random(seed)
    yield _shelves(Random(rng.getrandbits(64)))
    yield _trays(Random(rng.getrandbits(64)))
