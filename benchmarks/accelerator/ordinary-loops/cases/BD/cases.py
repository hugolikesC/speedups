"""Loop cases for reversed scales, floor boundaries and discarded readings."""


def packing_cost(n):
    total = 0
    for i in range(n):
        total += (i + 1) * (2 * i + 3)
    return total


def countdown_blocks(n, start, decrement, width):
    total = 0
    for i in range(n):
        total += (start - decrement * i) // width
    return total


def reflected_tiles(n, origin, pitch):
    total = 0
    for i in range(n):
        # Opposite coordinates cancel only on exact tile boundaries.
        total += -(i - origin) // pitch + (i - origin) // pitch
    return total


def rewind_frames(first, stop, group):
    total = 0
    for frame in range(first, stop, -1):
        total += (frame - 3) // -group
    return total


def split_allowance(n, budget, seats):
    total = 0
    for i in range(n):
        total += budget // (seats - i)
    return total


def dispatch_tally(n, capacity):
    total = 0
    for i in range(n):
        bin_number = (i - 1) // capacity
        total += i * i + 1
    return total


def rescan(n, zero, counts):
    total = 0
    for i in range(n):
        counts[0] += 1
        reading = 30 // (i - zero)
        reading = i + 1
        counts[1] += 1
        total += reading
    return total


def cases():
    yield packing_cost, (15,), {}
    yield packing_cost, (0,), {}
    yield countdown_blocks, (12, 13, 3, 5), {}
    yield countdown_blocks, (12, 13, 3, -5), {}
    yield countdown_blocks, (11, -9, -2, -4), {}
    yield countdown_blocks, (9, -11, 2), {"width": 4}
    yield countdown_blocks, (5, 4, 1, -2.0), {}
    yield countdown_blocks, (5, 4, 1, False), {}
    yield countdown_blocks, (5, 4, 1, 0), {}
    yield countdown_blocks, (0, 4, 1, 0), {}
    yield reflected_tiles, (17, 8, 4), {}
    yield reflected_tiles, (17, 8, -4), {}
    yield reflected_tiles, (6, -1, 1), {}
    yield reflected_tiles, (6, 6, -1), {}
    yield reflected_tiles, (1, 0, 0), {}
    yield rewind_frames, (14, -5, 4), {}
    yield rewind_frames, (-1, -12, -3), {}
    yield rewind_frames, (7, 7, 0), {}
    yield rewind_frames, (7, 6, 0), {}
    yield rewind_frames, (2, 7, None), {}

    yield split_allowance, (6, 31, 6), {}
    yield split_allowance, (7, 31, 6), {}
    yield split_allowance, (8, 31, -1), {}
    yield split_allowance, (8, -31, -1), {}
    yield split_allowance, (1, 0, 0), {}

    # A discarded quotient still runs on every entered iteration.
    yield dispatch_tally, (8, 3), {}
    yield dispatch_tally, (8, -3), {}
    yield dispatch_tally, (0, 0), {}
    yield dispatch_tally, (-2, None), {}
    yield dispatch_tally, (1, 0), {}
    yield dispatch_tally, (1, 0.0), {}
    yield dispatch_tally, (3,), {"capacity": None}
    yield rescan, (6, 6, [0, 0]), {}
    yield rescan, (6, -1, [0, 0]), {}
    yield rescan, (6, 0, [2, 2]), {}
    yield rescan, (6, 4), {"counts": [0, 0]}
    yield rescan, (0, 0, [3, 3]), {}
