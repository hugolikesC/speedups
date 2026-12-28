"""Within-job memoization modulo a common additive shift."""

from heapq import heappush, heapreplace
from random import Random


def _rooms(row):
    # Stable start order. Reuse the earliest finishing room, then lowest ID.
    rooms = []
    assigned = [0] * (len(row) // 2)
    for i in sorted(range(0, len(row), 2), key=row.__getitem__):
        if rooms and rooms[0][0] <= row[i]:
            room = rooms[0][1]
            heapreplace(rooms, (row[i + 1], room))
        else:
            room = len(rooms)
            heappush(rooms, (row[i + 1], room))
        assigned[i // 2] = room
    return tuple(assigned)


def _stencil(tile):
    # Bright local details on the 6 by 6 interior of an 8 by 8 tile.
    return bytes(255 if 4 * tile[i] >= (tile[i - 8] + tile[i + 8]
                                        + tile[i - 1] + tile[i + 1] + 32)
                 else 0 for base in range(9, 57, 8) for i in range(base, base + 6))


def _toll(grid):
    # Cheapest right/down path including both corners of a 6 by 6 grid.
    best = [grid[0]]
    for i in range(1, 6):
        best.append(best[-1] + grid[i])
    for i in range(6, 36, 6):
        best[0] += grid[i]
        for j in range(1, 6):
            left, above = best[j - 1], best[j]
            best[j] = grid[i + j] + (left if left < above else above)
    return best[-1]


def _operation(name):
    # f(row + c) is identical for weight zero, otherwise f(row) + weight*c.
    if name == "rooms":
        return _rooms, 0
    if name == "stencil":
        return _stencil, 0
    if name == "toll":
        return _toll, 11
    raise ValueError(name)


def direct(payload):
    name, rows = payload
    solve, _ = _operation(name)
    return tuple(map(solve, rows))


def strong(payload):
    name, rows = payload
    solve, _ = _operation(name)
    exact = {}
    answers = []
    for row in rows:
        value = exact.get(row)
        if value is None:
            value = solve(row)
            exact[row] = value
        answers.append(value)
    return tuple(answers)


def _shift_memo(rows, solve, weight):
    exact = {}
    shapes = {}
    ring = bytes(range(256)) * 2
    answers = []
    misses = skip = 0
    for row in rows:
        value = exact.get(row)
        if value is None:
            if skip:
                skip -= 1
                value = solve(row)
            else:
                origin = min(row) if row else 0
                start = 256 - origin
                key = row.translate(ring[start:start + 256]) if origin else row
                value = shapes.get(key)
                if value is None:
                    value = solve(key)
                    shapes[key] = value
                    misses += 1
                    if misses >= 8:
                        skip = 7
                else:
                    misses = 0
                if weight:
                    value += origin * weight
            exact[row] = value
        answers.append(value)
    return tuple(answers)


def optimized(payload):
    name, rows = payload
    solve, weight = _operation(name)
    return _shift_memo(rows, solve, weight)


def label():
    return ("Room assignments for recurring event schedules",
            "Local contrast masks for shaded texture tiles",
            "Minimum route tolls under changing per-cell fees",
            "Independent booking schedules with little reuse")


def _schedule(rng):
    row = bytearray()
    for _ in range(24):
        start = int(rng.random() * 90)
        row.extend((start, start + 1 + int(rng.random() * 21)))
    return bytes(row)


def _texture(rng):
    slope = int(rng.random() * 8)
    return bytes(slope * (i % 8) + 3 * (i // 8) + int(rng.random() * 36)
                 for i in range(64))


def _layout(rng):
    return bytes(1 + int(rng.random() * 80) for _ in range(36))


def _mix(rng, build, templates, settings):
    # Sample with replacement and occasionally add an unrelated row.
    bank = [build(rng) for _ in range(templates)]
    rows = []
    for _ in range(84):
        if rng.random() < 0.05:
            rows.append(build(rng))
        else:
            template = bank[int(rng.random() * templates)]
            shift = int(rng.random() * settings) * (128 // settings)
            rows.append(bytes(v + shift for v in template))
    return tuple(rows)


def cases(seed):
    rng = Random(seed)
    return {
        "first": ("rooms", _mix(rng, _schedule, 4, 12)),
        "second": ("stencil", _mix(rng, _texture, 3, 24)),
        "third": ("toll", _mix(rng, _layout, 5, 16)),
        "adverse": ("rooms", tuple(_schedule(rng) for _ in range(84))),
    }
