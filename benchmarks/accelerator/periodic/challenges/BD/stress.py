"""Copies made at reset time and followed through later updates."""


def cases():
    # Both copies and the difference must read the old first field.
    split = (
        (0, 0, 0, 0, -5),
        (1, 0, 0, 0, 0),
        (1, 0, 0, 0, 0),
        (-1, 0, 1, 0, 2),
    )
    yield "fanout", (13, -2, 7, -3), (split,), 1

    # Opposite signed copies cancel in one output but reinforce in another.
    split = (
        (0, 0, 0, 0, 0, 4),
        (1, 0, 0, 0, 0, 1),
        (-1, 0, 0, 0, 0, 2),
        (0, 1, 1, 0, 0, 0),
        (0, 1, -1, 0, 0, 0),
    )
    yield "lagged", (9, 2, -7, 5, 3), (split,), 2

    # A reset register is restored from one of two temporary copies.
    save = (
        (0, 0, 0, 0, 0),
        (1, 0, 0, 0, 0),
        (1, 0, 0, 0, 0),
        (0, 0, 0, 1, 0),
    )
    edit = (
        (0, 0, 0, 0, -4),
        (0, 1, 0, 0, 3),
        (0, 0, 0, 0, 2),
        (0, -1, 1, 1, 1),
    )
    restore = (
        (0, 1, 0, 0, 0),
        (0, 0, 0, 0, 9),
        (0, 0, 0, 0, -6),
        (0, 1, -1, 1, 0),
    )
    yield "restore", (-7, 4, 8, 11), (save, edit, restore), 221

    # The last full reset precedes a schedule boundary and a partial period.
    take = (
        (0, 0, 0, 1, 0),
        (0, 0, 0, 1, 0),
        (0, 1, 1, 0, 0),
        (0, 0, 0, 0, -1),
    )
    clear = tuple((0, 0, 0, 0, x) for x in (7, -5, 2, 8))
    fork = (
        (0, 1, 0, 0, 2),
        (0, 0, 0, 0, 3),
        (0, 1, 0, 0, 2),
        (0, 0, 1, 1, 0),
    )
    merge = (
        (1, 0, 0, 0, 0),
        (0, 0, 1, 0, 0),
        (1, 1, -1, 0, 0),
        (1, 0, 0, 1, 0),
    )
    yield "erase", (6, 3, -1, -9), (take, clear, fork, merge), 253

    # Every individual slot is reset each period. The two live values
    # move into pairs and cross back before those pairs are cleared.
    scatter = (
        (0, 0, 0, 0, 0, 0, 3),
        (0, 0, 0, 0, 0, 0, -2),
        (1, 0, 0, 0, 0, 0, 0),
        (1, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0),
    )
    gather = (
        (0, 0, 0, 0, 1, 1, -1),
        (0, 0, 1, 1, 0, 0, 1),
        (0, 0, 0, 0, 0, 0, 7),
        (0, 0, 0, 0, 0, 0, 2),
        (0, 0, 0, 0, 0, 0, 9),
        (0, 0, 0, 0, 0, 0, 4),
    )
    yield "relay", (5, -2, 1, 9, 7, -7), (scatter, gather), 254

    # Two delay lines take the same previous sample, then drift apart.
    signals = (4, -6, 11, -5, 0, 7, -2, 9, 13, -4, 1, 8, -7, 3, 14, 2)
    taps = []
    for i in range(1, 16):
        source = max(0, i - 2)
        bias = 0 if i <= 2 else (1 if i % 2 else -1)
        taps.append(tuple(int(j == source) for j in range(16)) + (bias,))
    schedule = tuple(((0,) * 16 + (signal,), *taps) for signal in signals)
    yield "echo", tuple(range(-7, 9)), schedule, 255

    # No step is a full reset, but the complete composition is constant.
    mirror = (
        (0, 0, 0, 0, 0),
        (1, 0, 0, 0, 0),
        (1, 0, 0, 0, 0),
        (0, 1, -1, 0, 0),
    )
    subtract = (
        (0, 1, -1, 0, 6),
        (0, -1, 1, 0, -8),
        (0, 0, 0, 1, 0),
        (0, 0, 0, 1, 0),
    )
    cancel = (
        (1, 1, 0, 0, 0),
        (1, 0, -1, 1, 0),
        (0, 0, 1, -1, -2),
        (0, 1, 1, -1, 0),
    )
    yield "masked", (3, -6, 7, -4), (mirror, subtract, cancel), 194

    # Stop one tick before a complete reset would discard both copies.
    split = ((0, 0, 0, 0), (1, 0, 0, 0), (1, 0, 0, 0))
    divert = ((0, 1, 0, 6), (0, 0, 0, -11), (0, 0, 1, -5))
    read = ((0, 0, 1, 0), (1, 0, 1, 0), (0, 0, 0, -2))
    wipe = ((0, 0, 0, 7), (0, 0, 0, 8), (0, 0, 0, 9))
    yield "before", (-1_000_000, 1_000_000, -9), (split, divert, read, wipe), 3
