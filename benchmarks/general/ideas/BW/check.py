"""Exhaustive small checks for the offset bound, ranking and streaming outputs."""

from itertools import chain, permutations, product

from experiment import direct, example, scheduled


def first(row, order):
    return next((i for i, rule in enumerate(order, 1) if rule in row), len(order))


def bounds():
    rules = tuple(range(5))
    checked = 0
    for width in range(1, 6):
        blocks = tuple(rules[i:i + width] for i in range(0, 5, width))
        orders = list(permutations(blocks))
        for blocks2 in orders:
            order = tuple(chain.from_iterable(blocks2))
            for bits in range(32):
                row = {i for i in rules if bits & (1 << i)}
                hit = next((b for b in blocks if row.intersection(b)), None)
                lower = 0 if hit is None else hit[0] - order.index(hit[0])
                assert first(row, rules) - first(row, order) >= lower
                checked += 1

        # Every histogram with 0, 1 or 2 first wins per block.
        for values in product(range(3), repeat=len(blocks)):
            wins = dict(zip(blocks, values))

            def burden(order):
                position = total = 0
                for block in order:
                    total += position * wins[block]
                    position += len(block)
                return total

            scale = width * len(blocks[-1])
            ranked = sorted(blocks, key=lambda b: -wins[b] * (scale // len(b)))
            assert burden(ranked) == min(map(burden, orders))
    print(checked, 'offset inequalities passed')


def differential():
    def hit(row, keys):
        return not row.isdisjoint(keys)

    rows = tuple(frozenset(i for i in range(5) if mask & (1 << i)) for mask in range(32))
    for rules in ((), (0,), (1, 2, 1, 3, 4, 0, 3), tuple(range(5))):
        for width in (None, 1, 2, 3, 8):
            for n in (0, 1, 4, 5, 31, 32):
                data = rows[:n]
                actual, _ = scheduled(hit, rules, data, sample=2, width=width, price=0, fixed=0)
                assert actual == [bool(row.intersection(rules)) for row in data]

    for name in ('fields', 'routes', 'topics', 'miss', 'shift', 'late'):
        hit, _, rules, data = example(name)
        expected = direct(hit, rules, data)
        for width, price in ((8, 0), (None, 16), (None, 128), (None, 256)):
            actual, audit = scheduled(hit, rules, data, width=width, price=price, fixed=2048)
            assert actual == expected
            if width is None and audit.sampled:
                assert price * audit.extra_calls + 2048 <= 1024 * 127 // 8
            if width == 8:
                assert audit.reordered == (name not in ('miss', 'shift'))
    print('differential checks passed')


if __name__ == '__main__':
    bounds()
    differential()
