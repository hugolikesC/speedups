"""Check range arguments, sequence arithmetic and callable parameters."""


def carton_units(n):
    total = 0
    for i in range(n):
        total += 3 * (i + 1)
    return total


def scaled_output(n, unit):
    total = 0
    for i in range(n):
        total += i * unit
    return total


def repeat_pattern(n, prefix, block):
    total = prefix
    for i in range(n):
        total += block * (i + 1)
    return total


def section_totals(n, rows, measure):
    total = 0
    for i in range(n):
        total += measure(rows[i])
    return total


def marked_slots(n, selected):
    total = 0
    for i in range(n):
        if i in selected:
            total += i + 1
    return total


def reading_error(n, target, transform):
    total = 0
    for i in range(n):
        total += transform(i - target)
    return total


def cases():
    for n in (0, 1, 5, True, False, 3.0, [3], (3,), None):
        yield carton_units, (n,), {}

    # Multiplying a sequence by zero still produces a sequence.
    yield scaled_output, (1, []), {}
    yield scaled_output, (2, (4,)), {}
    yield scaled_output, (0, "kg"), {}
    yield scaled_output, (1, 0.5), {}
    yield scaled_output, (5,), {"unit": 0.25}
    yield scaled_output, (4, True), {}

    # A list prefix changes in place. A tuple prefix gets rebound.
    yield repeat_pattern, (3, [9], [1, 2]), {}
    yield repeat_pattern, (3, (9,), (1, 2)), {}
    yield repeat_pattern, (2, []), {"block": (5, 6)}
    yield repeat_pattern, (2, (), [4]), {}
    yield repeat_pattern, (3, "A", "bc"), {}

    yield section_totals, (3, [[8], [], [9, 2]], len), {}
    yield section_totals, (2, ((3, -1), (4, 2)), sum), {}
    yield section_totals, (2, [[3, 1], []]), {"measure": min}
    yield section_totals, (0, [], []), {}
    yield section_totals, (1, [[5]], []), {}

    yield marked_slots, (6, [1, 3, 3]), {}
    yield marked_slots, (6, (False, True, 4.0)), {}
    yield marked_slots, (6, {2: 0, 5: 1}), {}
    yield marked_slots, (1, "0"), {}

    yield reading_error, (5, 1.5, abs), {}
    yield reading_error, (5, 1.5, round), {}
    yield reading_error, (4, 2), {"transform": bool}
