"""Look up the original tote-label run for a manufacturing order and step."""

from random import Random


def project(row):
    """A traveler number ends with a two-digit routing step."""
    return 100 * row[0] + row[1]


def special(rows, requests):
    first = {}
    order = step = None
    for i, row in enumerate(rows):
        if row[0] != order or row[1] != step:
            order, step = row[0], row[1]
            first.setdefault(100 * order + step, i)
    return tuple(first.get(number, -1) for number in requests)


def _print_log(draw, order_count, minimum, spread, pending_divisor):
    base = 100000 + draw(800000)
    runs, pending = [], []
    for order in range(base, base + order_count):
        part = 100 + draw(40)
        totes = minimum + draw(spread)
        last_qty = 1 + draw(24)
        released = 2 + draw(2)
        for stage in range(1, released + 1):
            runs.append((order, 10 * stage, part, totes, last_qty))
        pending.append((order, 10 * (released + 1)))

    # At reconciliation, reprint one corrected label per hundred originals.
    # Choose different runs for the corrections so a tote is revised at most once.
    fixes = sum(run[3] for run in runs) // 100
    originals, reprints = [], []
    for j, (order, step, part, totes, last_qty) in enumerate(runs):
        wrong = 0
        if draw(len(runs) - j) < fixes:
            wrong = 1 + draw(totes)
            fixes -= 1
        for tote in range(1, totes + 1):
            qty = last_qty if tote == totes else 24
            if tote == wrong:
                reprints.append((order, step, part, tote, qty, 1))
                qty = qty - 1 if qty > 1 else 2
            originals.append((order, step, part, tote, qty, 0))

    # The planner also checks travelers for steps awaiting release.
    count = 48 + draw(17)
    outstanding = count // pending_divisor
    requests = []
    for left in range(count, 0, -1):
        if draw(left) < outstanding:
            order, step = pending[draw(len(pending))]
            outstanding -= 1
        else:
            order, step, _, _, _ = runs[draw(len(runs))]
        requests.append(100 * order + step)
    return tuple(originals + reprints), tuple(requests)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    return {
        "ordinary": _print_log(draw, 20 + draw(7), 14, 9, 8),
        "adverse": _print_log(draw, 160 + draw(33), 1, 2, 2),
    }
