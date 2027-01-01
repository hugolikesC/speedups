"""Check updates whose effects can outlive the arithmetic they contribute."""


def postage(n):
    total = 0
    for i in range(n):
        total += 3 + 2 * i
    return total


def adjusted_postage(n, adjustments):
    total = 0
    for i in range(n):
        total += adjustments.pop(0)
        total += 3 + 2 * i
    return total


def label_offsets(n, offsets):
    total = 0
    for i in range(n):
        offsets += [total]
        total += 2 * i + 1
    return total


def relay_units(n, bins):
    total = 0
    for i in range(n):
        bins[i] -= 1
        bins[i + 1] += 1
        total += i + 1
    return total


def close_drawers(n, takings, deposits):
    """Deposit each balance and return the cash left to deposit."""
    total = 0
    for i in range(n):
        total += takings.pop(0)
        deposits.append(total)
        total = 0
    return total


def shift_pay(n, tips, crew):
    total = 0
    for i in range(n):
        total += tips.pop(0) // crew[i]
        total += 40 + 5 * i
    return total


def cases():
    for n in (0, 1, 6, 19):
        yield postage, (n,), {}

    # Zero and cancelling adjustments still consume entries.
    yield adjusted_postage, (3, [0, 0, 0, 8]), {}
    yield adjusted_postage, (2,), {"adjustments": [7, -7, 4]}
    yield adjusted_postage, (2, [0.0, 0]), {}
    yield adjusted_postage, (3, [0, None, 5]), {}
    yield adjusted_postage, (0, []), {}

    yield label_offsets, (4, []), {}
    yield label_offsets, (), {"n": 3, "offsets": [9]}
    yield label_offsets, (0, []), {}

    # Intermediate bins regain their starting counts after the next transfer.
    yield relay_units, (4, [8, 5, 7, 4, 0]), {}
    yield relay_units, (2, [5, 3]), {}
    yield relay_units, (2, [4, 1, None]), {}

    yield close_drawers, (3, [14, 0, 9, 8], []), {}
    yield close_drawers, (1, [0]), {"deposits": [3]}
    yield close_drawers, (3, [10, 4], [7]), {}
    yield close_drawers, (0, [], [8]), {}

    # The current tip has already been removed when division fails.
    yield shift_pay, (3, [11, 5, 7], [2, 3, 1]), {}
    yield shift_pay, (1, [8, 9], [0]), {}
    yield shift_pay, (3, [8, 9, 10], [2, 0, 1]), {}
    yield shift_pay, (0, [8], [0]), {}
