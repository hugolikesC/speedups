"""Column ink demand from overlapping color separations on a label sheet."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not (0 <= n <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid record count or sheet width")
    state = (seed + 173) % (1 << 64)

    def draw(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) % (1 << 64)
        return (state * limit) >> 64

    # Nonzero plate percentages of several stock colors. Channel identity
    # does not affect the total amount of ink requested in a column.
    swatches = ((90, 65, 10), (55, 95), (76, 8, 88), (20, 40, 85, 12),
                (95,), (60, 40, 40, 97), (12, 85, 24), (40, 80))
    events = []
    while len(events) < n:
        # One horizontal band of labels, independent of previous bands.
        across = min(max(1, horizon), 2 + draw(5))
        height = 40 + draw(141)
        for cell in range(across):
            left = cell * horizon // across
            right = (cell + 1) * horizon // across
            width = right - left
            left += width // 30 + draw(width // 15 + 1)
            right -= width // 30 + draw(width // 15 + 1)
            width = right - left
            tints = swatches[draw(len(swatches))]
            remaining = n - len(events)
            if len(tints) > remaining:
                tints = (75 + draw(26),)

            # Keep the white caption strictly inside the nominal artwork
            # where resolution permits. Remove the same area on every plate.
            caption = 2 * len(tints) <= remaining and draw(5) < 2
            if caption:
                x = left + width // 4 + draw(width // 6 + 1)
                y = right - width // 4 - draw(width // 6 + 1)
                cut_height = height // 5 + draw(height // 4 + 1)

            for tint in tints:
                # Some color panels have a narrower edge than the base.
                a, b = left, right
                if draw(3) == 0:
                    a += draw(width // 12 + 1)
                    b -= draw(width // 12 + 1)
                events.append((a, b, height * tint))
                if caption:
                    events.append((x, y, -cut_height * tint))
            if len(events) == n:
                break
    return horizon, tuple(events)


def direct(horizon, events):
    """Rasterize the ink demand at small widths using column differences."""
    changes = [0] * (horizon + 1)
    for left, right, ink in events:
        changes[left] += ink
        changes[right] -= ink
    changes.pop()
    histogram = Counter(accumulate(changes))
    return tuple(sorted(histogram.items()))
