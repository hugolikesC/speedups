"""Grid boundary checks with signed coordinates and opposing inequalities."""


def label_cost(n):
    total = 0
    for i in range(n):
        total += 4 * i * i + 3 * i + 1
    return total


def survey_marks(width, height, level):
    total = 0
    for x in range(width):
        for y in range(height):
            if -6 * x + 4 * y == level and -x - y < -1:
                total += 1 + x * x + 3 * y
    return total


def alignment(horizontal, vertical, phase):
    total = 0
    for x in range(-5, 6):
        for y in range(-4, 5):
            if horizontal * x + vertical * y == phase:
                total += 70 - 3 * x + 2 * y
    return total


def narrow_strip(first, stop, low, high):
    total = 0
    for x in range(first, stop):
        for y in range(-6, 5):
            if 2 * x - 3 * y < -low and -2 * x + 3 * y < high:
                total += 45 + x * x - x * y + 2 * y
    return total


def overlap_penalty(first, stop, cutoff):
    total = 0
    for x in range(first, stop, -2):
        for y in range(6, -7, -3):
            if -3 * x - 2 * y > cutoff and -x + y <= 1:
                total -= (x - 2 * y) ** 2 + 3
    return total


def probe_trace(first, step, limit, trace):
    total = 0
    for x in range(first, -6, -2):
        for y in range(4, -6, step):
            if -2 * x + y < limit:
                trace[0] += 1
                trace[1] = (x, y)
                total += 24 // (y - 2 * x)
    return total


def cases():
    yield label_cost, (11,), {}
    yield label_cost, (0,), {}

    # Odd levels cannot be reached. The extreme levels touch one corner.
    yield survey_marks, (8, 7, -5), {}
    yield survey_marks, (8, 7, -6), {}
    yield survey_marks, (8, 7, 0), {}
    yield survey_marks, (8, 7, -42), {}
    yield survey_marks, (8, 7, 24), {}
    yield survey_marks, (-3, 7, 0), {}
    yield survey_marks, (4, -3, 0), {}

    yield alignment, (-3, -2, 7), {}
    yield alignment, (-3, 2), {"phase": -7}
    yield alignment, (0, -1, -2), {}
    yield alignment, (-2, 0, 1), {}
    yield alignment, (-2, 0, -10), {}
    yield alignment, (0, 0, 0), {}
    yield alignment, (0, 0, -1), {}

    # Strict bounds one unit apart exclude every integer.
    yield narrow_strip, (-6, 7, -3, -2), {}
    yield narrow_strip, (-6, 7, -3, -1), {}
    yield narrow_strip, (-8, -1, -5, 3), {}
    yield narrow_strip, (-3, 5, 2, -2), {}
    yield narrow_strip, (0, -5, -2, 5), {}
    yield narrow_strip, (-6, 7, -31, -29), {}
    yield narrow_strip, (-6, 7, -30, -29), {}
    yield narrow_strip, (-6, 7, 23, 25), {}

    yield overlap_penalty, (6, -7, -6), {}
    yield overlap_penalty, (6, -7, -7), {}
    yield overlap_penalty, (-1, -8, 3), {}
    yield overlap_penalty, (-6, 2, -2), {}

    # Raising the limit from zero to one admits division by zero.
    yield probe_trace, (5, -2, 0, [0, None]), {}
    yield probe_trace, (5, -2, 1, [0, None]), {}
    yield probe_trace, (5, -3, 1), {"trace": [2, None]}
    yield probe_trace, (-6, 0, 0, [0, None]), {}
    yield probe_trace, (5, 0, 0, [0, None]), {}
