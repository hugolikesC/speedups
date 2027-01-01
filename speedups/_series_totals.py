"""Independent first-call totals for combinations of integer operations."""


def _capacity(n, cut, requests, start, old, new, check):
    width = len(requests)
    if check:
        # First count how often each weekday occurs in the two intervals.
        total = 0
        for i, demand in enumerate(requests):
            first = (i - start) % width
            before = (cut + width - 1 - first) // width
            all_days = (n + width - 1 - first) // width
            total += before*min(demand, old) + (all_days-before)*min(demand, new)
        return total
    total = 0
    for lo, hi, cap in ((0, cut, old), (cut, n, new)):
        cycles, remainder = divmod(hi-lo, width)
        total += cycles * sum(min(cap, v) for v in requests)
        total += sum(min(cap, requests[(start+lo+i) % width]) for i in range(remainder))
    return total


def evaluate(request, check):
    kind, args = request
    if kind == "clocks":
        from ._clock_totals import equal
        count = equal(*args[:-1], check)
        return count if args[-1] else args[0]-count
    if kind == "capacity":
        return args[-1] * _capacity(*args[:-1], check)
    if kind == "serials":
        from ._loop_totals import digits
        first, stop, prices = args
        # Decimal text has a single character at zero. The digit loop
        # deliberately omits zero, so add it only if this range starts there.
        return (digits(stop, prices, check) - digits(first, prices, check)
                + (prices[0] if first == 0 else 0))
    if kind == "changes":
        from .walk import _reference, _solve
        links, labels, equal, fee, start, n = args
        if check:
            charges = tuple(int((v == labels[j]) == equal) for v, j in zip(labels, links))
            return fee * _reference(links, charges, ((start,n),))[0][1]
        charges = tuple(fee if (labels[i] == labels[j]) == equal else 0
                        for i, j in enumerate(links))
        return _solve(links, charges, ((start,n),))[0][1]
    if kind in ("counters", "packs"):
        # A fixed adjustment after the loop applies just once.
        n, charge, constant, scale = args
        if kind == "packs":
            if check:
                from ._rounded_check import oracle
                result = oracle(n, *charge, (0, 0, 1) + (0,)*7)
            else:
                from .rounded import _linear
                result = _linear(n, *charge)
        else:
            if check:
                from ._piecewise_check import oracle
                result = oracle(n, charge)
            else:
                from .piecewise import _solve
                result = _solve(n, charge)
        return constant + scale * result
    raise ValueError("unknown combined loop")
