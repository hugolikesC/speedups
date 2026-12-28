"""Daily shelf prices for one item and an index of price cuts."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    prices = []
    sales = []
    regulars = (499, 529, 549, 579, 599)
    discounts = (50, 70, 100, 100, 120, 150)
    durations = (3, 5, 7, 7, 7, 10, 14)
    for cycle in range(60 + pick(21)):
        if cycle % 6 == 0:
            regular = regulars[pick(len(regulars))]
        prices.extend([regular] * (16 + pick(20)))
        start = len(prices)
        offer = regular - discounts[pick(len(discounts))]
        prices.extend([offer] * durations[pick(len(durations))])
        sales.append((start, len(prices)))

    n = len(prices)
    requests = []
    for i in range(72 + pick(17)):
        # Compare trailing windows with the same windows a year earlier.
        day = 730 + pick(n - 729)
        spans = [(end - width, end)
                 for end in (day, day - 365)
                 for width in (7, 30, 60, 90, 180, 365)]

        # Review promotions alongside their preceding two weeks.
        for _ in range(1 + pick(5)):
            start, stop = sales[pick(len(sales))]
            spans.extend(((start - 14, start), (start, stop), (start - 14, stop)))

        # Custom historical lookbacks can cut through any plateau.
        for _ in range(12 + pick(36)):
            width = 1 + pick(730)
            left = pick(n - width + 1)
            spans.append((left, left + width))

        if i % 8 == 0:
            spans.append((day, day))
        if i % 7 == 0:
            spans.append(spans[0])
        requests.append(tuple(spans))
    return {"shelf-price-history": (tuple(prices), requests)}


def _blocks(cuts):
    """Map each positive count to its largest fitting power-of-two row."""
    by_count = [None]
    row = tuple(cuts)
    width = 1
    size = len(row)
    while width <= size:
        by_count.extend([(row, width)] * min(width, size - width + 1))
        if 2 * width > size:
            break
        row = tuple(a if a <= b else b for a, b in zip(row, row[width:]))
        width *= 2
    return tuple(by_count)


class _PriceIndex:
    __slots__ = ("prices", "prefix", "blocks")

    def __init__(self, spec):
        cuts = []
        prefix = [0]
        previous = spec[0]
        for day, price in enumerate(spec):
            if price < previous:
                cuts.append((price, day))
            prefix.append(len(cuts))
            previous = price
        self.prices = spec
        self.prefix = tuple(prefix)
        self.blocks = _blocks(cuts)

    def apply(self, request):
        prices, prefix, blocks = self.prices, self.prefix, self.blocks
        answers = []
        append = answers.append
        for left, right in request:
            if left == right:
                append((None, None))
                continue
            # The first minimum is at left or at a strictly later price cut.
            start = prefix[left + 1]
            stop = prefix[right]
            if start < stop:
                row, width = blocks[stop - start]
                a, b = row[start], row[stop - width]
                best = a if a <= b else b
                if best[0] < prices[left]:
                    append(best)
                    continue
            append((prices[left], left))
        return tuple(answers)


def special(spec):
    return _PriceIndex(spec)
