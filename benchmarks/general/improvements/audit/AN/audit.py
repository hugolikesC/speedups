"""Differential and metamorphic tests for memoization modulo shifts."""

import importlib.util
from itertools import combinations, product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def paths():
    for right in combinations(range(10), 5):
        pos = 0
        walk = [pos]
        for step in range(10):
            pos += 1 if step in right else 6
            walk.append(pos)
        yield tuple(walk)


def reference(kind, row, walks):
    if kind == "toll":
        return min(sum(row[i] for i in walk) for walk in walks)
    if kind == "stencil":
        grid = [row[i:i + 8] for i in range(0, 64, 8)]
        result = bytearray()
        for y in range(1, 7):
            for x in range(1, 7):
                center = grid[y][x]
                contrast = sum(center - grid[y + dy][x + dx]
                               for dy, dx in ((0, 1), (-1, 0), (1, 0), (0, -1)))
                result.append(255 if contrast >= 32 else 0)
        return bytes(result)

    # A linear search for the earliest finish breaks ties by the first ID.
    assignments = [None] * (len(row) // 2)
    free = []
    bookings = ((start, i, row[2 * i + 1]) for i, start in enumerate(row[::2]))
    for start, i, stop in sorted(bookings):
        if free and min(free) <= start:
            room = free.index(min(free))
            free[room] = stop
        else:
            room = len(free)
            free.append(stop)
        assignments[i] = room
    return tuple(assignments)


def descriptor(kind, row):
    """Diagnostic keys for potentially larger classes. No solver uses these."""
    if kind == "rooms":
        ticks = bytes(sorted(set(row)))
        ranks = bytes.maketrans(ticks, bytes(range(len(ticks))))
        return row.translate(ranks), 0
    if kind == "toll":
        layer = [i // 6 + i % 6 for i in range(36)]
        minima = [256] * 11
        for d, fee in zip(layer, row):
            minima[d] = min(minima[d], fee)
        return bytes(fee - minima[d] for d, fee in zip(layer, row)), sum(minima)

    # Remove the plane through three interior samples. Keep signed residuals.
    origin = row[18]
    dx, dy = row[19] - origin, row[26] - origin
    key = tuple(v - origin - (i % 8 - 2) * dx - (i // 8 - 2) * dy
                for i, v in enumerate(row) if i not in (0, 7, 56, 63))
    return key, 0


def calendar_variants():
    # The same 45 bookings under 256 choices of the eight internal ticks.
    pairs = list(combinations(range(10), 2))
    order = pairs[::2] + pairs[1::2]
    for options in product((0, 7), repeat=8):
        ticks = [0] + [24 * i + x for i, x in enumerate(options, 1)] + [255]
        yield bytes(ticks[t] for pair in order for t in pair)


def room_edges():
    ticks = (0, 1, 127, 128, 129, 254, 255)
    pairs = tuple(combinations(ticks, 2))
    yield b""
    for a, b in product(pairs, repeat=2):
        row = bytes(a + b)
        yield row
        yield row * 2
    yield bytes([0, 3, 0, 5, 3, 6])
    yield bytes([0, 5, 0, 3, 3, 6])
    yield bytes([0, 255]) * 260
    yield b""


def base_grid():
    grid = bytearray(17 + (13 * i + 7 * (i // 6)) % 39 for i in range(36))
    grid[1], grid[6] = 246, 8
    return grid


def layer_fees():
    for mask in range(256):
        grid = base_grid()
        grid[0], grid[35] = mask, (37 * mask) % 256
        for i in range(1, 35):
            d = i // 6 + i % 6
            if d >= 2 and mask & (1 << (d - 2)):
                grid[i] += d
        yield bytes(grid)


def single_fee(index, fees):
    grid = base_grid()
    for fee in fees:
        grid[index] = fee
        yield bytes(grid)


def two_probes(trial, rows):
    # Find the single varying coordinate without being told its position.
    i, = (j for j, col in enumerate(zip(*rows)) if min(col) != max(col))
    low = min(rows, key=lambda row: row[i])
    high = max(rows, key=lambda row: row[i])
    first, last = trial.direct(("toll", (low, high)))
    return tuple(min(last, first + row[i] - low[i]) for row in rows)


def signed_pairs():
    # Opposite signed differences congruent modulo 256. Only the cheaper
    # of positions 1 and 6 appears in the optimum on an otherwise flat grid.
    for residue in (1, 2, 126, 127, 128, 129, 130, 254, 255):
        for delta in (residue, residue - 256):
            for anchor in (max(0, -delta), min(255, 255 - delta)):
                grid = bytearray([anchor]) * 36
                grid[0], grid[-1] = 0, 0
                grid[6] += delta
                yield bytes(grid)
                grid[0], grid[-1] = 255, 17
                yield bytes(grid)


def ramps():
    for a, b, bump in product(range(-3, 4), range(-3, 4), (7, 8)):
        tile = bytearray(96 + a * (i % 8) + b * (i // 8) for i in range(64))
        tile[9] += bump
        tile[54] += 40
        tile[0], tile[7], tile[56], tile[63] = 255, a + 3, b + 3, 255
        yield bytes(tile)


def extreme_tiles():
    for values in product((0, 255), repeat=6):
        tile = bytearray([0, 255]) * 32
        for pos, value in zip((1, 8, 9, 10, 17, 62), values):
            tile[pos] = value
        yield bytes(tile)
        for corner in (0, 7, 56, 63):
            tile[corner] ^= 255
        yield bytes(tile)


def jobs():
    for kind, length in (("rooms", 0), ("toll", 36), ("stencil", 64)):
        yield "empty", kind, ()
        yield "singleton", kind, (bytes([255]) * length,)
    yield "bookings", "rooms", tuple(room_edges())
    yield "calendar", "rooms", tuple(calendar_variants())
    yield "congruent", "toll", tuple(signed_pairs())
    yield "layers", "toll", tuple(layer_fees())
    yield "one-fee", "toll", tuple(single_fee(12, range(256)))
    for i in range(36):
        yield "sweep", "toll", tuple(single_fee(i, (173, 11, 203, 12, 72, 173)))
    yield "gradients", "stencil", tuple(ramps())
    yield "extremes", "stencil", tuple(extreme_tiles())


def equal(got, expected):
    if type(got) is not type(expected):
        return False
    if type(got) is tuple:
        return len(got) == len(expected) and all(equal(x, y) for x, y in zip(got, expected))
    return got == expected


def verify(label, rows, actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError(f"{label} invalid stream type or length")
    for i, (got, want) in enumerate(zip(actual, expected)):
        if not equal(got, want):
            raise AssertionError(f"{label} row {i} {rows[i]!r}, expected {want!r}, got {got!r}")


def diagnose(trial, subject, kind, rows, expected):
    # Count the supplied memoizer's calls with a typed, direct solver callback.
    # The unmodified public function has already been tested separately.
    calls = 0

    def solve(row):
        nonlocal calls
        calls += 1
        return trial.direct((kind, (row,)))[0]

    result = subject._memo(rows, solve, kind)
    verify("diagnostic " + kind, rows, result, expected)
    classes = {}
    for row, value in zip(rows, expected):
        key, offset = descriptor(kind, row)
        reduced = value - offset if kind == "toll" else value
        if not equal(classes.setdefault(key, reduced), reduced):
            raise AssertionError(f"inconsistent proposed class for {kind} {row!r}")
    return calls, len(classes)


def main(original, improved):
    trial = load("source", original)
    subject = load("subject", improved)
    walks = tuple(paths())
    assert len(set(walks)) == 252
    retained = []
    total = 0
    print("case rows distinct-inputs memo-calls proposed-classes distinct-answers")
    for label, kind, rows in jobs():
        expected = tuple(reference(kind, row, walks) for row in rows)
        both = trial.direct((kind, rows)), subject.improved((kind, rows))
        for method, output in zip(("direct", "improved"), both):
            verify(f"{method} {kind} {label}", rows, output, expected)
        if label in ("one-fee", "sweep"):
            prediction = two_probes(trial, rows)
            verify("two probes " + label, rows, prediction, expected)
            if label == "one-fee":
                print("two probe costs", prediction[0], prediction[-1])
        if len(rows) >= 2 and label != "sweep":
            calls, classes = diagnose(trial, subject, kind, rows, expected)
            print(label, len(rows), len(set(rows)), calls, classes, len(set(expected)))
        retained.append((label, rows, both, expected))
        total += len(rows)
    for label, rows, both, expected in retained:
        for output in both:
            verify("retained " + label, rows, output, expected)
    print("PASS", len(retained), "jobs,", total, "rows per method,",
          2 * len(retained), "retained streams")


if __name__ == "__main__":
    main(*sys.argv[1:])
