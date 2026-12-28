"""Trade squared gray-level error against the number of constant pixel runs."""

from bisect import bisect_right
from random import Random


def label():
    return ("Calibrate a grayscale diagram encoder across a quality grid",
            "Try a short list of compression presets on a textured thumbnail")


def _runs(pixels):
    # Vertex j is the boundary after j pixels. Every nonempty interval is legal.
    sums = [0]
    squares = [0]
    for level in pixels:
        sums.append(sums[-1] + level)
        squares.append(squares[-1] + level * level)
    incoming = []
    for end in range(1, len(pixels) + 1):
        row = []
        for start in range(end):
            n = end - start
            total = sums[end] - sums[start]
            gray = (total + n // 2) // n
            error = squares[end] - squares[start] + gray * (n * gray - 2 * total)
            row.append((start, error))
        incoming.append(tuple(row))
    return tuple(incoming)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Broad bands of ink with blended boundaries and slight tone variation.
    width = 32 + pick(9)
    tones = (12 + pick(24), 75 + pick(36), 140 + pick(42), 221 + pick(24))
    ink = pick(len(tones))
    diagram = []
    while len(diagram) < width:
        if diagram:
            ink = (ink + 1 + pick(len(tones) - 1)) % len(tones)
            diagram.append((diagram[-1] + tones[ink]) // 2)
        diagram.extend(tones[ink] + pick(7) - 3 for _ in range(3 + pick(6)))

    # A short horizontal smoothing filter gives neighboring pixels shared detail.
    noise = [pick(256) for _ in range(34 + pick(9))]
    texture = [(a + 2 * b + c) // 4 for a, b, c in zip(noise, noise[1:], noise[2:])]
    presets = (0, 4, 8, 12, 16, 24, 32, 48, 64, 80, 96, 128)
    return {
        'ordinary': ('route', _runs(diagram[:width]), tuple(q*q for q in range(65))),
        'adverse': ('route', _runs(texture), tuple(q*q for q in presets)),
    }


def _frontier(errors, low, high):
    # Build the lower envelope in descending run count. Its first field is
    # the first integer penalty where this count is preferred to all earlier ones.
    frontier = []
    for count in range(len(errors) - 1, 0, -1):
        error = errors[count]
        if error is None:
            continue
        while frontier:
            start, more, previous = frontier[-1]
            gap = more - count
            first = (error - previous + gap - 1) // gap
            if first > start:
                break
            frontier.pop()
        if not frontier:
            first = low
        if first <= high:
            frontier.append((first, count, error))
    return frontier


def special(payload):
    """Compile feasible prefix costs by run count for this batch of penalties."""
    kind, incoming, fees = payload
    if kind != 'route':
        raise ValueError(kind)
    if not fees:
        return ()
    low, high = min(fees), max(fees)
    fronts = [[(low, 0, 0)]]
    for end, row in enumerate(incoming, 1):
        errors = [None] * (end + 1)
        for start, distortion in row:
            for _, k, base in fronts[start]:
                new = base + distortion
                old = errors[k + 1]
                if old is None or new < old:
                    errors[k + 1] = new
        fronts.append(_frontier(errors, low, high))

    final = fronts[-1]
    starts = [first for first, _, _ in final]
    answers = []
    for fee in fees:
        _, count, error = final[bisect_right(starts, fee) - 1]
        answers.append((error + count * fee, count))
    return tuple(answers)
