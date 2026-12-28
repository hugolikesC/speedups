"""Preview the colors of an hourly home electricity report."""

from bisect import bisect_left, bisect_right
from random import Random


_LEVELS = (50, 250, 500, 750, 1000)


def label():
    return "Home meter import and export heatmap"


def score(item, read):
    """Signed per mille of the selected hourly reference, toward zero."""
    net = item + read("shift_wh")
    if net > 0:
        return net * 1000 // read("import_wh")
    if net < 0:
        reference = read("export_wh") or read("import_wh")
        return -((-net) * 1000 // reference)
    return 0


def post(value):
    """Zero is neutral. The two directions have five intensities each."""
    if value < 0:
        return -bisect_right(_LEVELS, -value)
    return bisect_right(_LEVELS, value)


def _boundaries(settings):
    # Each returned integer is the FIRST raw reading in a higher color.
    zero = -settings["shift_wh"]
    incoming = settings["import_wh"]
    outgoing = settings["export_wh"] or incoming
    left = tuple(zero + 1 - (t * outgoing + 999) // 1000 for t in reversed(_LEVELS))
    right = tuple(zero + (t * incoming + 999) // 1000 for t in _LEVELS)
    return left + right


def special(payload):
    """Invert the color boundaries, then track crossings on repeated pages."""
    initial, frames = payload
    settings = dict(initial)
    previous = edges = order = None
    output = []
    radius = len(_LEVELS)
    for changes, items in frames:
        old_edges = edges
        if changes or edges is None:
            settings.update(changes)
            edges = _boundaries(settings)

        if items != previous:
            # No index construction on pages that may be seen only once.
            colors = [bisect_right(edges, x) - radius for x in items]
            answer = tuple(colors)
            order = None
        elif old_edges != edges:
            if order is None:
                order = sorted(range(len(items)), key=items.__getitem__)
                readings = [items[i] for i in order]
                cuts = [bisect_left(readings, e) for e in old_edges]
            new = [bisect_left(readings, e) for e in edges]
            if new != cuts:
                crossed = sum(abs(a - b) for a, b in zip(cuts, new))
                if crossed > len(items):
                    # A large change can push one tile through many shades.
                    # Paint the disjoint new runs once in that case.
                    start = 0
                    for shade, stop in enumerate(new + [len(items)], -radius):
                        for i in order[start:stop]:
                            colors[i] = shade
                        start = stop
                else:
                    for a, b in zip(cuts, new):
                        if a < b:
                            for i in order[a:b]:
                                colors[i] -= 1
                        elif b < a:
                            for i in order[b:a]:
                                colors[i] += 1
                answer = tuple(colors)
                cuts = new
        output.append(answer)
        previous = items
    return tuple(output)


def _below(rng, n):
    return int(rng.random() * n)


def _meter(rng, days, solar):
    # Each reading is net Wh over one hour. Model morning and evening demand,
    # an occasional appliance cycle and a variable midday rooftop surplus.
    samples = []
    standby = 90 + _below(rng, 110)
    for _ in range(days):
        sunlight = solar * (30 + _below(rng, 71)) // 100
        cycle = 7 + _below(rng, 15)
        for hour in range(24):
            usage = standby + _below(rng, 70)
            if 6 <= hour < 9 or 17 <= hour < 22:
                usage += 250 + _below(rng, 720)
            elif 9 <= hour < 17:
                usage += 75 + _below(rng, 275)
            if hour == cycle:
                usage += 700 + _below(rng, 1100)
            generation = sunlight * max(0, 36 - (hour - 12) ** 2) // 36
            samples.append(5 * ((usage - generation + 2) // 5))
    return samples


def _preview(rng):
    incoming = 1200 + 50 * _below(rng, 15)
    initial = (("shift_wh", 0), ("import_wh", incoming), ("export_wh", 0))
    samples = _meter(rng, 7, 1800 + _below(rng, 1400))
    frames = [((), tuple(samples))]
    shift = 0
    for _ in range(7):
        shift -= 5 * (1 + _below(rng, 4))
        frames.append(((("shift_wh", shift),), tuple(samples)))

    outgoing = 2100 + 50 * _below(rng, 10)
    for _ in range(7):
        outgoing -= 25 * (1 + _below(rng, 3))
        frames.append(((("export_wh", outgoing),), tuple(samples)))
    frames.append(((), tuple(samples)))

    # Two estimated intervals are corrected in the next meter download.
    for day in (1, 4):
        samples[day * 24 + 8] += 50 + 5 * _below(rng, 25)
    frames.append(((), tuple(samples)))
    for _ in range(7):
        incoming += 25 * (1 + _below(rng, 3))
        frames.append(((("import_wh", incoming),), tuple(samples)))

    frames.append(((("export_wh", 0), ("shift_wh", 0)), tuple(samples)))
    shift = 0
    for _ in range(7):
        shift += 5 * (1 + _below(rng, 6))
        frames.append(((("shift_wh", shift),), tuple(samples)))
    return initial, tuple(frames)


def _archive(rng):
    initial = (("shift_wh", 0), ("import_wh", 1500), ("export_wh", 0))
    frames = []
    for week in range(26):
        # The selected archive starts and ends partway through a week.
        days = 3 if week == 0 else 5 if week == 25 else 7
        samples = _meter(rng, days, 900 + week * 85 + _below(rng, 400))
        changes = []
        if week % 3 == 1:
            changes.append(("shift_wh", 10 * (_below(rng, 31) - 15)))
        if week % 4 == 2:
            changes.append(("import_wh", 900 + 100 * _below(rng, 14)))
        if week % 5 == 3:
            changes.append(("export_wh", 0 if week % 2 else 1800 + 100 * _below(rng, 10)))
        frames.append((tuple(changes), tuple(samples)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _preview(rng), "adverse": _archive(rng)}
