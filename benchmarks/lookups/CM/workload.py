"""Long, scattered elevation queries along a transect across a lake."""

from random import Random


def _island(width, draw):
    # Join irregularly spaced elevations, rounding down to whole metres.
    ridge = [1]
    top = 90 + draw(220)
    while len(ridge) < width:
        run = min(32 + draw(97), width - len(ridge))
        start = ridge[-1]
        end = 1 if len(ridge) + run == width else 4 + draw(top)
        ridge.extend(start + (end - start) * k // run for k in range(1, run + 1))
    return ridge


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    widths = [400 + draw(450) for _ in range(4)]
    widths.insert(1 + draw(3), 2100 + draw(500))
    heights = []
    for width in widths:
        if heights:
            heights.extend([0] * (16 + draw(72)))
        heights.extend(_island(width, draw))

    n = len(heights)
    low, high = n // 8, 2 * n // 5
    requests = []
    for batch in range(71 + draw(9)):
        intervals = []
        for _ in range(16 + draw(9)):
            length = low + draw(high - low + 1)
            left = draw(n - length + 1)
            intervals.append((left, left + length))
        if batch == 0:
            intervals[0] = (0, n // 3)  # Crosses at least one flat lake reach.
        if batch % 8 == 0:
            point = draw(n + 1)
            intervals[-1] = (point, point)
        if batch % 5 == 0:
            intervals[1] = intervals[0]
        requests.append(tuple(intervals))
    requests.append(())
    return {"terrain-profile": (tuple(heights), requests)}


def _lowest(heights, left, right):
    value = min(heights[left:right])
    return value, heights.index(value, left, right)


class _Profile:
    def __init__(self, heights):
        self.heights = heights
        n = len(heights)
        level = min(heights)
        # One shared pair for every gap ending at a lake sample. The extra
        # sample at n is outside every valid interval, including [n, n).
        marked = heights + (level,)
        water = []
        while len(water) <= n:
            i = marked.index(level, len(water))
            water.extend([(level, i)] * (i + 1 - len(water)))
        self.water = water

        # A second, much smaller index covers windows entirely on land.
        self.step = step = 1 << (n.bit_length() // 2)
        self.blocks = tuple(_lowest(heights, i, min(i + step, n))
                            for i in range(0, n, step))

    def _land(self, left, right):
        step, blocks = self.step, self.blocks
        first, last = left // step, (right - 1) // step
        if first == last:
            return _lowest(self.heights, left, right)

        # Reuse an edge block's winner whenever it survives clipping.
        a, b = blocks[first], blocks[last]
        if a[1] < left:
            a = _lowest(self.heights, left, (first + 1) * step)
        if b[1] >= right:
            b = _lowest(self.heights, last * step, right)
        return min((a, b) + blocks[first + 1:last])

    def apply(self, request):
        water = self.water
        result = []
        for left, right in request:
            hit = water[left]
            if hit[1] < right:
                result.append(hit)
            elif left == right:
                result.append((None, None))
            else:
                result.append(self._land(left, right))
        return tuple(result)


def special(spec):
    return _Profile(spec)
