"""Print jobs with omitted, overridden and positional-only bundle sizes.

An optimizer can reuse the wrong period across calls or bind a keyword to
the wrong parameter. A binding error precedes even an empty loop, whereas
division by zero matters only if a job actually reaches the calculation.
"""


def loose_sheets(n, period=7, unit=3):
    # Each job adds three sheets. Charge for loose sheets outside a full bundle.
    return sum(unit * ((3 * i + 2) % period) for i in range(n))


def inspection(n, start=5, *, period=8, span=2):
    # The inspection drum steps backwards. Its period is keyword-only.
    total = 0
    for i in range(n):
        if (start - 3 * i) % period < span:
            total += i + 1
    return total


def seals(n, period=5, /, fee=4):
    # Only complete bundles need a seal. The period is positional-only.
    return sum(fee for i in range(n) if (i + 1) % period == 0)


def handling(n, *, period=0):
    # Both full bundles and loose sheets depend on the same supplied size.
    return sum(3 * (i // period) + i % period for i in range(n))


def cases():
    """Interleave equivalent spellings, changed periods and invalid calls."""
    yield loose_sheets, (29,), {}
    yield loose_sheets, (29,), {"unit": 5}
    yield loose_sheets, (29,), {"unit": 5, "period": 4}
    yield loose_sheets, (29, 4, 5), {}
    yield loose_sheets, (), {"period": 7, "n": 29}
    yield loose_sheets, (29,), {"period": 7.0}
    yield loose_sheets, (29,), {"period": -7}
    yield loose_sheets, (29,), {}
    yield loose_sheets, (0, 7), {"period": 7}
    yield loose_sheets, (12, 7), {"period": 4}

    yield inspection, (64,), {}
    yield inspection, (64,), {"span": 3, "period": 6}
    yield inspection, (64, -1), {"period": 6, "span": 3}
    yield inspection, (), {"span": 2, "n": 64, "period": 8, "start": 5}
    yield inspection, (17,), {"period": 1}
    yield inspection, (17,), {"span": 0}
    yield inspection, (17,), {"period": -5, "span": -2}
    yield inspection, (0,), {"period": 0}
    yield inspection, (1,), {"period": 0}
    yield inspection, (8, 5, 8), {}

    for n in (4, 5, 6):
        yield seals, (n,), {"fee": 2}
        yield seals, (n, 5), {"fee": 2}
    yield seals, (11, 3), {}
    yield seals, (0,), {"period": 5}
    yield seals, (11,), {"period": 3}

    yield handling, (0,), {}
    yield handling, (1,), {}
    yield handling, (120,), {"period": 9}
    yield handling, (120,), {"period": -9}
    yield handling, (), {"period": 1, "n": 7}
    yield handling, (0,), {"period": 0}
    yield handling, (1,), {"period": 0}
