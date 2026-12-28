"""Resolve complete colour-by-size price status pages from a revision ledger."""

from random import Random


def project(row):
    return 100 * row[1] + 10 * row[2] + row[3]


def special(rows, requests):
    """Keep the first revision of each variant in the requested styles."""
    styles = {sku // 100 for sku in requests}
    first = {}
    for pos, row in enumerate(rows):
        if row[1] in styles:
            first.setdefault(project(row), pos)
    return tuple(first.get(sku, -1) for sku in requests)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    styles = tuple(1000 + 250 * i + pick(250) for i in range(32))
    history = []

    def publish(variant):
        style, colour, size, regular, discount, live = variant
        selling = (regular * (10 - discount) + 5) // 10
        history.append((len(history) + 1, style, colour, size, regular, selling, live))

    # Older lines came in two colours and four core sizes. Their ledger
    # entries stop before the current collection launches.
    for group, legacy in ((styles[:4], True), (styles[4:], False)):
        variants = []
        for style in group:
            regular = 100 * (14 + pick(76)) + 99
            if legacy:
                colours = (1 + pick(2), 3 + pick(2))
            else:
                colours = (1, 2, 3, 4)
            limited = colours[pick(len(colours))]
            for colour in colours:
                if legacy or colour == limited:
                    low, high = 2, 5
                else:
                    low, high = 1 + pick(2), 6 - pick(2)
                for size in range(low, high + 1):
                    variant = (style, colour, size, regular, 0, 1)
                    variants.append(variant)
                    publish(variant)

        changes = 24 if legacy else 240 + pick(81)
        for _ in range(changes):
            j = pick(len(variants))
            style, colour, size, regular, discount, live = variants[j]
            if pick(5):
                discount = (discount + 1 + pick(3)) % 4
            else:
                live = 1 - live
            variants[j] = (style, colour, size, regular, discount, live)
            publish(variants[j])

    def pages(selection):
        # The export layout includes options never offered for this style.
        return tuple(style * 100 + colour * 10 + size
                     for style in selection
                     for colour in range(1, 5)
                     for size in range(1, 7))

    rows = tuple(reversed(history))
    current = styles[4 + pick(28)]
    return {
        "ordinary": (rows, pages((current,))),
        "adverse": (rows, pages(styles[:4])),
    }
