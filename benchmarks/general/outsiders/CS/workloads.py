"""Test vertical registration of a print pass over preprinted label stock."""

from random import Random


def label():
    return ("Check label alignment on production rolls from several print lines",
            "Check feed settings during setup of a new roll stock")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def symmetric(radius):
        return draw(2 * radius + 1) - radius

    def form():
        # Each text field has different clearance above and below it.
        rules = []
        for j in range(10 + draw(4)):
            above, below = 180 + draw(251), 180 + draw(251)
            rules.append((j, 1, below))
            rules.append((-j, -1, above))
        return tuple(rules)

    stock = form()
    lines = [(100 + i, symmetric(18), symmetric(230)) for i in range(12)]
    production = []
    for _ in range(32 + draw(8)):
        # One pass per line in each polling round. Rethreading can move the
        # starting offset while the feed pitch stays close to the line setting.
        for i, (line, pitch, start) in enumerate(lines):
            if draw(24) == 0:
                start = symmetric(230)
                lines[i] = (line, pitch, start)
            production.append((line, (pitch + symmetric(2), start + symmetric(55))))

    new_stock = form()
    sweep = []
    # A setup test varies two settings in random order to spread any drift
    # over the grid. Actual offsets differ slightly from the nominal ones.
    for roll in range(4):
        settings = [(pitch, start) for pitch in range(-200, 201, 20)
                    for start in range(-300, 301, 150)]
        while settings:
            i = draw(len(settings))
            pitch, start = settings[i]
            settings[i] = settings[-1]
            settings.pop()
            measured = (pitch + symmetric(3), start + symmetric(22))
            sweep.append((500 + roll, measured))

    return {"ordinary": ("point", stock, tuple(production)),
            "adverse": ("point", new_stock, tuple(sweep))}


def _generic(op, rules, rows):
    if op == "point":
        return tuple(all(a * x + b * y <= c for a, b, c in rules)
                     for _, (x, y) in rows)
    if op == "message":
        return tuple(not any(s in text for s in rules) for _, text in rows)
    if op == "demand":
        return tuple(all(x <= y for x, y in zip(values, rules)) for _, values in rows)
    raise ValueError(op)


def special(payload):
    op, rules, rows = payload
    if op != "point" or len(rules) < 4 or len(rules) % 2:
        return _generic(op, rules, rows)

    # Decode each pair of half-planes as low <= j * pitch + start <= high.
    bands = []
    for k in range(0, len(rules), 2):
        j, b, high = rules[k]
        a, d, neg_low = rules[k + 1]
        if b != 1 or d != -1 or a != -j:
            return _generic(op, rules, rows)
        bands.append((j, -neg_low, high))

    first, lo, hi = bands[0]
    last, bottom, top = bands[-1]
    middle = bands[1:-1]
    intervals = {}
    results = []
    for _, (pitch, start) in rows:
        saved = intervals.get(pitch)
        if saved is None:
            # Reject a bad mounting or a large accumulated drift cheaply.
            shift = first * pitch
            low, high = lo - shift, hi - shift
            if not low <= start <= high:
                results.append(False)
                continue
            shift = last * pitch
            low = max(low, bottom - shift)
            high = min(high, top - shift)
            if not low <= start <= high:
                results.append(False)
                continue
            for j, left, right in middle:
                shift = j * pitch
                if left - shift > low:
                    low = left - shift
                if right - shift < high:
                    high = right - shift
            intervals[pitch] = low, high
        else:
            low, high = saved
        results.append(low <= start <= high)
    return tuple(results)
