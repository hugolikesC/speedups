"""Two synthetic catalog views for complete JSON snapshots."""

from itertools import islice
from random import Random

TONES = ("Pearl", "Sand", "Clay", "Moss", "Deep blue", "Café", "桜", "Ink")
# Negative SKU numbers leave stock, positive ones return. Empty polls are intentional.
STOCK = (
    (), (-1,), (), (1,), (-19, -27), (19,), (-62,), (27, 62),
    (-37, -38, -39, -40, -41, -42, -43, -44, -45, -46, -47, -48),
    (), (37, 38, 39, 40), (41, 42, 43, 44, 45, 46, 47, 48),
    (-52,), (-53,), (52,), (53,), (-8, -10, -12), (8, 10, 12),
)

FACETS = (
    ("Size", ("A3", "A4", "A5", "A6", "B5", "Letter", "Legal", '12" × 12"')),
    ("Colour", ("Ivory", "White", "Crème", "Charcoal", "Sea blue", "Leaf",
                "Lemon", "Rosé", "Sand", "Violet", "桜", "Ink")),
    ("Finish", ("Matt", "Gloss", "Silk", "Linen", "Felt", "Uncoated")),
    ("Weight", ("80 g/m²", "90 g/m²", "100 g/m²", "120 g/m²", "140 g/m²",
                "160 g/m²", "180 g/m²", "200 g/m²", "250 g/m²", "300 g/m²")),
    ("Pack", ("10 sheets", "20 sheets", "25 sheets", "50 sheets", "100 sheets", "250 sheets")),
    ("Mill", ("Mill 01", "Mill 02", "Mill 03", "Mill 04", "Mill 05", "Mill 06",
              "Mill 07", "Mill 08", "Mill 09", "Mill 10", "Mill 11", "Mill 12")),
    ("Recycled", ("0%", "30%", "50%", "70%", "100%")),
)
# Toggle one option per click. None clears all filters.
CLICKS = (
    None, ("Size", "A4"), ("Size", "Letter"), ("Finish", "Matt"),
    ("Colour", "Ivory"), ("Colour", "White"), ("Colour", "Ivory"),
    ("Colour", "White"), ("Finish", "Matt"), ("Size", "Letter"), ("Size", "A4"),
    ("Weight", "160 g/m²"), ("Weight", "200 g/m²"), ("Recycled", "100%"),
    ("Finish", "Uncoated"), ("Recycled", "100%"), ("Pack", "25 sheets"),
    ("Pack", "50 sheets"), ("Finish", "Uncoated"), None,
    ("Mill", "Mill 03"), ("Mill", "Mill 09"), ("Size", '12" × 12"'), None,
)


def _publish(snapshots, render):
    # A token is a complete immutable record in one fixed schema. Keep the
    # registry across withdrawals but rebuild every published container.
    versions, stream = {}, []
    for rows in snapshots:
        table, values = {}, {}
        for name, token in rows:
            version = versions.setdefault(token, len(versions))
            table[name] = version
            if version not in values:
                values[version] = render(token)
        stream.append((table, values))
    return stream


def swatches(seed):
    rng = Random(seed)

    def histogram(index):
        bins = [0] * 8
        bins[index % 8] = 24
        for _ in range(40):
            bins[rng.randrange(8)] += 1
        return tuple(bins)

    # Two backing options for the same print at the start of each supplier lot.
    stock = []
    for i in range(144):
        stock.append(stock[-1] if i % 12 == 1 else histogram(i))
    samples = [stock[i] if i % 3 == 0 else histogram(i) for i in range(60)]
    return stock, samples


def _matches(seed):
    stock, samples = swatches(seed)
    ranks = [sorted((sum((a - b) ** 2 for a, b in zip(query, item)), sku)
                    for sku, item in enumerate(stock, 1)) for query in samples]
    live = set(range(1, len(stock) + 1))
    for poll, changes in enumerate(STOCK):
        for sku in changes:
            if sku < 0:
                live.remove(-sku)
            else:
                live.add(sku)
        rows = []
        for i, ranking in enumerate(ranks):
            best = tuple(islice((pair for pair in ranking if pair[1] in live), 4))
            rows.append((f"{TONES[i % 8]} / sample {i + 1:02d}", (samples[i], best)))
        first = (0, 18, 48)[poll // 6]
        pins = [("★ " + name, token) for name, token in rows[first:first + 6]]
        yield pins + rows


def _result(token):
    histogram, best = token
    return {"histogram": list(histogram),
            "matches": [{"sku": sku, "distance2": score} for score, sku in best],
            "exact": best[0][0] == 0}


def papers(seed):
    rng = Random(seed)
    return [(tuple(rng.choice(options) for _, options in FACETS), rng.randrange(5) < 3)
            for _ in range(2040)]


def _filters(seed):
    inventory = papers(seed)
    selected = set()
    for click in CLICKS:
        if click is None:
            selected.clear()
        else:
            selected.symmetric_difference_update((click,))
        active = [tuple(o for o in options if (field, o) in selected)
                  for field, options in FACETS]
        groups = [(i, picks) for i, picks in enumerate(active) if picks]
        counts = [{o: [0, 0] for o in options} for _, options in FACETS]
        total = pickup = 0
        for product, local in inventory:
            failed = [i for i, picks in groups if product[i] not in picks]
            if not failed:
                total += 1
                pickup += local
            # A bucket ignores filters in its own group. A product failing
            # one group contributes only there, and two failures exclude it.
            if len(failed) < 2:
                for i in failed or range(len(FACETS)):
                    bucket = counts[i][product[i]]
                    bucket[0] += 1
                    bucket[1] += local
        filters = tuple((FACETS[i][0], picks) for i, picks in groups)
        rows = [("Results", ("summary", total, pickup, filters))]
        for i, (field, options) in enumerate(FACETS):
            for option in sorted(options, key=lambda o: -counts[i][o][0]):
                token = ("bucket", *counts[i][option], option in active[i])
                rows.append((f"{field} / {option}", token))
        yield rows


def _facet(token):
    kind, count, pickup, detail = token
    row = {"count": count, "pickup": pickup}
    if kind == "summary":
        row["filters"] = {field: list(picks) for field, picks in detail}
    else:
        row["selected"] = detail
    return row


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    return {"n-swatch-matches": _publish(_matches(seed), _result),
            "n-paper-facets": _publish(_filters(seed), _facet)}
