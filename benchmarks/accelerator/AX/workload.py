"""Case replenishment previews from supermarket product counters."""

from random import Random


def label():
    return "Supermarket drinks case replenishment"


def score(item, read):
    """Return the signed shortage in individual units."""
    product = str((item >> 32) & 31)
    plan = read("plan_" + product)
    if plan < 0:
        target = 0
    elif plan:
        target = plan
    else:
        target = read("reserve_" + product)
        route = str(item >> 37)
        minutes = read("minutes_" + route)
        if minutes:
            pace = read("rate_" + product)
            if pace:
                exposure = minutes * read("traffic_" + route)
                target += (pace * exposure + 143999) // 144000
    return target - ((item >> 16) & 65535) + (item & 65535)


def post(value):
    """The stockroom dispatches only sealed cases of twelve."""
    return (value + 11) // 12 if value > 0 else 0


def special(payload):
    """Factor the common target out of changing cumulative counter readings."""
    initial, frames = payload
    plan, reserve, rate, minutes, traffic = ([0] * 32 for _ in range(5))
    columns = {"plan": plan, "reserve": reserve, "rate": rate,
               "minutes": minutes, "traffic": traffic}
    bindings = {}
    for field, value in initial:
        name, digits = field.split("_")
        index = int(digits)
        column = columns[name]
        column[index] = value
        bindings[field] = column, index, name in ("minutes", "traffic")

    # A fixed or paused target has zero demand coefficient.
    bases = [r if p == 0 else max(0, p) for p, r in zip(plan, reserve)]
    factors = [v if p == 0 else 0 for p, v in zip(plan, rate)]
    exposure = [m * t for m, t in zip(minutes, traffic)]
    targets = [None] * 1024
    empty = (None,) * 32
    answers = []
    for changes, items in frames:
        for field, value in changes:
            column, index, route_field = bindings[field]
            if value == column[index]:
                continue
            column[index] = value
            if route_field:
                new = minutes[index] * traffic[index]
                if exposure[index] != new:
                    exposure[index] = new
                    start = index << 5
                    targets[start:start+32] = empty
            else:
                mode = plan[index]
                base = reserve[index] if mode == 0 else max(0, mode)
                factor = rate[index] if mode == 0 else 0
                if base != bases[index] or factor != factors[index]:
                    bases[index], factors[index] = base, factor
                    targets[index::32] = empty

        frame = []
        append = frame.append
        for item in items:
            key = item >> 32
            target = targets[key]
            if target is None:
                p = key & 31
                demand = factors[p] * exposure[key >> 5]
                target = targets[key] = bases[p] + (demand + 143999) // 144000
            gap = target - ((item >> 16) & 65535) + (item & 65535)
            append((gap + 11) // 12 if gap > 0 else 0)
        answers.append(tuple(frame))
    return tuple(answers)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def stream(busy):
        # Eighteen stores. Ordinary service has six stores per route.
        # On a busy day each store has its own delivery window.
        routes = 18 if busy else 3
        fields = []
        for p in range(12):
            mode = -1 if p == 0 else 12 * (4 + draw(7)) if p in (1, 2) else 0
            fields.extend(((f"plan_{p}", mode),
                           (f"reserve_{p}", 6 * (1 + draw(4))),
                           (f"rate_{p}", 0 if p == 11 else 36 + draw(285))))
        for r in range(routes):
            fields.extend(((f"minutes_{r}", 60 * (1 + draw(8))),
                           (f"traffic_{r}", 70 + draw(81))))

        # The supplied counter includes the opening balance. Cases enter
        # in multiples of twelve, while sales are counted in single units.
        counters = []
        for _ in range(18 * 12):
            supplied = 12 * (120 + draw(3200))
            counters.append((supplied, supplied - draw(145)))

        frames = []
        for f in range(24):
            changes = []
            if f and busy:
                for r in range(routes):
                    changes.extend(((f"minutes_{r}", 5 * draw(145)),
                                    (f"traffic_{r}", 95 + draw(116))))
                for p in range(12):
                    if draw(4) == 0:
                        changes.append((f"rate_{p}", 60 + draw(301)))
            elif f and f % 4:
                r = draw(routes)
                if f % 3:
                    changes.append((f"traffic_{r}", 70 + draw(81)))
                else:
                    changes.append((f"minutes_{r}", 15 * draw(33)))
                if f % 5 == 0:
                    changes.append((f"rate_{draw(12)}", 36 + draw(285)))
            if f and f % 6 == 0:
                changes.extend(((f"plan_{draw(12)}", (-1, 0, 0, 72, 96)[draw(5)]),
                                (f"reserve_{draw(12)}", 6 * (1 + draw(4)))))

            items = []
            first = draw(18)
            for offset in range(18 - draw(3)):
                store = (first + offset) % 18
                route = store % routes
                for p in range(12):
                    j = 12 * store + p
                    supplied, sold = counters[j]
                    sold = min(supplied, sold + draw(24 if busy else 11))
                    if supplied - sold < 18:
                        supplied += 12 * (5 + draw(6))
                    counters[j] = supplied, sold
                    item = (route << 37) | (p << 32) | (supplied << 16) | sold
                    items.append(item)
                if draw(9) == 0:
                    # A terminal retransmits one reading from its report.
                    items.append(items[-1-draw(12)])
            frames.append((tuple(changes), tuple(items)))
        return tuple(fields), tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}
