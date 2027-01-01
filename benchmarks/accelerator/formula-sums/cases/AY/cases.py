"""Whole boxes, signed balances and loose items in packing schedules."""


def _cartons(n, pack, fee):
    # A quote for x items charges fee cents for each carton opened.
    # Zero needs none. Each positive carton count occurs pack times
    # except for the final, possibly incomplete, run of quotes.
    runs, tail = divmod(max(0, n-1), pack)
    want = fee*(pack*runs*(runs+1)//2 + tail*(runs+1))
    return ("Carton fees",
            "sum(fee * ((x + pack - 1)//pack) for x in range(n))",
            {"n": n, "pack": pack, "fee": fee}, want)


def _gaps(n):
    # Squared empty slots in the last 12-slot tray. Negating a floor of
    # a negative quantity rounds up, including exactly filled trays.
    # The gap sequence is 0, 11, 10, ..., 1 in each dozen.
    runs, tail = divmod(n, 12)
    cycle = 11*12*23//6
    want = runs*cycle
    if tail:
        missing = 12-tail
        want += cycle - missing*(missing+1)*(2*missing+1)//6
    return ("Tray gaps",
            "sum((-12 * ((-x)//12) - x)**2 for x in range(n))",
            {"n": n}, want)


def _reserve(stock, pack):
    # Weigh stock and shipments in micrograms. A shortfall of even one
    # unit requires another whole box. Sum cubed balances in boxes over
    # shipments from 0 to twice the stock, retaining their signs.
    # Pair balances at equal distances on either side of zero. Exact
    # multiples cancel. Each other pair adds q**3 - (q+1)**3. These
    # differences telescope over complete blocks of pack distances.
    blocks, tail = divmod(stock, pack)
    want = -(pack-1)*blocks**3 - tail*(3*blocks*(blocks+1)+1)
    return ("Signed box reserves",
            "sum(((stock - x)//pack)**3 for x in range(n))",
            {"n": 2*stock+1, "stock": stock, "pack": pack}, want)


def _loose(rate, carry, pack):
    # After x deliveries the loose pieces are what's left after filling
    # all possible boxes. With rate coprime to pack each residue occurs
    # once in a cycle, so the sum of cubes is a squared triangular number.
    return ("Loose pieces",
            "sum((rate*x + carry - pack*((rate*x + carry)//pack))**3 "
            "for x in range(n))",
            {"n": pack, "rate": rate, "carry": carry, "pack": pack},
            (pack*(pack-1)//2)**2)


def _samples(blocks, pack):
    # For each lot of x+1 pieces, choose two distinct full boxes in
    # order and one loose sample. The final exact fill and a zero lot
    # both contribute zero. Grouping instead from zero puts every loose
    # count with every full count q below blocks. Sum q*(q-1) over q.
    pairs = blocks*(blocks-1)*(blocks-2)//3
    return ("Paired box inspections",
            "sum(((x + 1)//pack) * (((x + 1)//pack) - 1) * "
            "(x + 1 - pack*((x + 1)//pack)) for x in range(n))",
            {"n": blocks*pack, "pack": pack}, pairs*(pack*(pack-1)//2))


def _delays(pack, carry):
    # The target grows by one box per shift. Each shift supplies one
    # item less than a box. Weight squared backlog by the shift index.
    # The first carry shifts meet target, then the next pack shifts are
    # short one box. Only the final shift is short two.
    last = carry+pack+1
    want = pack*(2*carry+pack+1)//2 + 4*last
    return ("Late boxes",
            "sum(x * (x - ((batch*x + carry)//pack))**2 for x in range(n))",
            {"n": last+1, "batch": pack-1, "carry": carry, "pack": pack}, want)


def cases():
    return (_cartons(10**15, 24, 39),
            _gaps(27),
            _reserve(480_000_000_000_001, 48_000_000_000),
            _loose(65, 13, 48),
            _samples(113, 36),
            _delays(25, 4))
