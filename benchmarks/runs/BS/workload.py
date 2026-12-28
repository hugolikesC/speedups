"""Horizontal cell advances in a tabbed, run-length encoded text stream."""

from random import Random


_SPACE, _TAB, _LF, _FIRST_LINE = 0, 1, 2, 3


def _cells(body, phase, width):
    column = phase
    for char in body:
        column += width - column % width if char == "\t" else 1
    return column - phase


def _layout(width, bodies):
    # Each stored line has an implicit LF. Only a single cell can end off-stop.
    nexts = tuple(((p + 1) % width,) + (0,) * (2 + len(bodies))
                  for p in range(width))
    costs = tuple((1, width - p, 0) +
                  tuple(_cells(body, p, width) for body in bodies)
                  for p in range(width))
    return nexts, costs


def cases(seed):
    rng = Random(seed)

    def draw(lo, hi):
        # Use only Random.random's reproducible sequence.
        return lo + int(rng.random() * (hi - lo + 1))

    width = 4 if draw(0, 1) == 0 else 8
    bodies = tuple("\t".join("x" * draw(1, 2 * width)
                             for _ in range(draw(2, 5)))
                   for _ in range(draw(3, 6)))
    spec = _layout(width, bodies)
    requests = [(0, ()), (width - 1, ((_TAB, 0), (_FIRST_LINE, 2)))]
    limits = (32, 3, 4)
    for _ in range(draw(72, 88)):
        runs = []
        for _ in range(draw(4, 10)):
            # Literal fragments can leave a partial line before a repeated row.
            for _ in range(draw(0, 5)):
                symbol = draw(_SPACE, _LF)
                runs.append((symbol, draw(1, limits[symbol])))
            line = _FIRST_LINE + draw(0, len(bodies) - 1)
            runs.append((line, draw(384, 960)))
        # A fragment can end partway into the following line.
        if draw(0, 1):
            runs.append((_SPACE, draw(1, 2 * width)))
        requests.append((draw(0, width - 1), tuple(runs)))
    return {"tabbed-lines": (spec, requests)}


class _Display:
    def __init__(self, spec):
        self.costs = spec[1]

    def apply(self, request):
        phase, runs = request
        costs = self.costs
        width = len(costs)
        aligned = costs[0]
        total = 0
        for symbol, count in runs:
            if symbol == _SPACE:
                total += count
                phase = (phase + count) % width
            elif count:
                # The first copy resets the phase even for a tab at a stop.
                total += costs[phase][symbol] + (count - 1) * aligned[symbol]
                phase = 0
        return phase, total


def special(spec):
    return _Display(spec)
