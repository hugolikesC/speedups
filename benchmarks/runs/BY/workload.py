"""Reversible drives on a drum with a signed revolution counter."""

from random import Random


def cases(seed):
    random = Random(seed).random

    def pick(limit):
        return int(random() * limit)

    # Teeth per drive pulse, with the same gears available in reverse.
    forward = (1, 2, 4, 8, 3 + 2 * pick(3), 9 + 2 * pick(4))
    gears = len(forward)
    strides = forward + tuple(-d for d in forward)
    nexts = tuple(tuple((s + d) % 64 for d in strides) for s in range(64))
    costs = tuple(tuple((s + d) // 64 for d in strides) for s in range(64))

    requests = [(0, ()), (63, ((0, 0), (0, 1)))]
    for _ in range(78):
        runs = []
        for _ in range(10 + pick(23)):
            runs.append((pick(gears), 144 + pick(225)))
            if pick(4):
                runs.append((gears + pick(gears), pick(16)))
        requests.append((pick(64), tuple(runs)))
    return {"drum-counter": ((nexts, costs), requests)}


class _Counter:
    __slots__ = ("_size", "_strides")

    def __init__(self, spec):
        nexts, costs = spec
        self._size = len(nexts)
        # At tooth zero the new tooth and signed turns encode the full stride.
        self._strides = tuple(
            tooth + self._size * turns for tooth, turns in zip(nexts[0], costs[0])
        )

    def apply(self, request):
        position, runs = request
        strides = self._strides
        for symbol, count in runs:
            position += strides[symbol] * count
        turns, tooth = divmod(position, self._size)
        return tooth, turns


def special(spec):
    """Build a counter for a constant-stride, signed-wrap drum."""
    return _Counter(spec)
