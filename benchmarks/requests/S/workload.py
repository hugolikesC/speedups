"""Production quotes and conditional work orders. All times are integer minutes."""
from random import Random


def _draw(seed):
    # Only Random.random() determines the sequence. Reject a partial final bin.
    random = Random(seed).random

    def below(n):
        limit = (1 << 53) - (1 << 53) % n
        while True:
            bits = int(random() * (1 << 53))
            if bits < limit:
                return bits % n

    return below


def _earlier(a, b):
    if a is None:
        return b
    return a if b is None else min(a, b)


# Desk components comprise 12 worktops, 8 frames and 3 drawer units.
# Each has four slots for finished stock, two blank ETAs and prep time.
_DELAY, _PREP, _JIG, _BAY, _APPROVED, _TRANSIT = 92, 94, 97, 105, 111, 119
_PART, _CORE, _ROUTE, _QUOTE = 23, 46, 142, 718


def _desk(q, read, ask):
    if q < _PART:  # Blank from either supplier.
        a, b = read(_DELAY), read(_DELAY + 1)
        return _earlier(None if a is None else a + read(4 * q + 1),
                        None if b is None else b + read(4 * q + 2))
    if q < _CORE:
        i = q - _PART
        if read(4 * i):
            return 0
        ready = ask(i)
        if ready is None:
            return None
        pool = 0 if i < 12 else 1 if i < 20 else 2
        return max(ready, read(_PREP + pool)) + read(4 * i + 3)
    if q < _ROUTE:  # Common in-house subassembly before choosing drawers.
        top, frame = divmod(q - _CORE, 8)
        jig = read(_JIG + frame)
        if jig is None:
            return None
        a, b = ask(_PART + top), ask(_PART + 12 + frame)
        return None if a is None or b is None else max(a, b, jig) + 16
    if q < _QUOTE:
        model, outside = divmod(q - _ROUTE, 2)
        pair, drawer = divmod(model, 3)
        bay = read(_BAY + 2 * drawer + outside)
        if bay is None:
            return None
        unit = ask(_PART + 20 + drawer)
        if unit is None:
            return None
        if not outside:
            core = ask(_CORE + pair)
            return None if core is None else max(bay, core, unit) + 20 + 4 * drawer
        # Partner collects the loose parts, bypassing the in-house jig.
        top, frame = divmod(pair, 8)
        a, b = ask(_PART + top), ask(_PART + 12 + frame)
        if a is None or b is None:
            return None
        arrival = max(a, b, unit) + read(_TRANSIT)
        return max(bay, arrival) + 12 + 6 * drawer

    model = q - _QUOTE
    local = ask(_ROUTE + 2 * model)
    if not read(_APPROVED + (model // 3) % 8):
        return local
    return _earlier(local, ask(_ROUTE + 2 * model + 1))


def _desks(draw):
    slots = []
    for _ in range(23):
        slots.extend((draw(2), 30 + draw(120), 60 + draw(140), 8 + draw(18)))
    slots[80] = 1  # The first drawer unit is initially stocked.
    slots.extend((0, 10, 30, 20, 40))
    slots.extend(draw(90) for _ in range(8))
    slots.extend(15 + draw(120) for _ in range(6))
    slots.extend((1, 1, 1, 0, 1, 1, 0, 1))
    slots.append(35)
    initial = tuple(slots)
    scheduled = {
        4: {81: 175}, 5: {80: 0}, 9: {80: 1},
        24: {_JIG + 3: None}, 27: {_JIG + 3: initial[_JIG + 3]},
        41: {_DELAY: None}, 42: {_DELAY: 0},
        53: {_APPROVED + 3: 1}, 68: {_TRANSIT: 60},
        76: {_BAY: None}, 77: {_BAY: initial[_BAY]},
    }
    frames = []
    for t in range(96):
        if t in scheduled:
            edits = scheduled[t]
        elif t % 6 == 0:
            edits = {}
        elif t % 5 == 0:
            edits = {_DELAY + 1: draw(30)}
        elif t % 3 == 0:
            index = 4 * draw(20)
            edits = {index: 1 - slots[index]}
        else:
            edits = {4 * draw(23) + 1 + draw(2): 25 + draw(165)}
        for index, value in edits.items():
            slots[index] = value

        # Three finishes per catalog page, plus two pinned comparisons.
        first = (t // 3) % 12
        page = tuple(_QUOTE + ((first + k) % 12) * 24 + variant
                     for k in range(3) for variant in range(24))
        requests = () if t in (20, 64) else page + (_QUOTE, _QUOTE + 287)
        frames.append((edits, requests))
    return initial, _QUOTE + 288, _desk, frames


# Eight garment lines with ten ordered jobs per line. Slot blocks hold blank
# arrivals, artwork approvals, decoration supplies, prep and line release times,
# equipment rates, then five fields per order.
_ART, _SUPPLY, _STATION, _LINE, _RATE, _JOB = 12, 28, 36, 38, 46, 62
_READY, _FINISH, _SLACK = 32, 192, 272


def _garments(q, read, ask):
    if q < _READY:
        design, route = divmod(q, 2)
        approval = read(_ART + design)
        material = read(_SUPPLY + 2 * (design % 4) + route)
        return max(approval, material, read(_STATION + route)) + (15 if route == 0 else 6)
    if q < _FINISH:
        order, route = divmod(q - _READY, 2)
        pos = _JOB + 5 * order
        blank, design = read(pos), read(pos + 1)
        return max(read(blank), ask(2 * design + route))
    if q < _SLACK:
        order = q - _FINISH
        line, position = divmod(order, 10)
        start = ask(q - 1) if position else read(_LINE + line)
        if start is None:
            return None
        pos = _JOB + 5 * order
        lots, forced = read(pos + 2), read(pos + 3)
        best = None
        for route in ((0, 1) if forced is None else (forced,)):
            rate = read(_RATE + 2 * line + route)
            if rate is not None:
                ready = ask(_READY + 2 * order + route)
                setup = 18 if route == 0 else 3
                best = _earlier(best, max(start, ready) + setup + lots * rate)
        return best

    order = q - _SLACK
    end = ask(_FINISH + order)
    return None if end is None else read(_JOB + 5 * order + 4) - end


def _shift(draw):
    slots = [draw(90) for _ in range(38)]
    slots.extend(draw(60) for _ in range(8))
    for _ in range(8):
        slots.extend((2 + draw(2), 5 + draw(3)))
    for job in range(80):
        method = draw(6)
        slots.extend((draw(12), draw(16), 1 + draw(10), method if method < 2 else None,
                      120 + 35 * (job % 10) + draw(60)))
    return slots


def _plans(draw):
    state = _shift(draw)
    initial = tuple(state)
    frames = []
    for t in range(96):
        shift, revised = divmod(t, 2)
        if not t:
            edits = {}
        elif not revised:
            fresh = _shift(draw)
            edits = {i: v for i, v in enumerate(fresh) if state[i] != v}
        else:
            # Receiving updates and quantity corrections before production.
            edits = {i: draw(100) for i in range(12)}
            edits.update({i: draw(100) for i in range(_SUPPLY, _RATE)})
            for line in range(8):
                job = 10 * line + draw(10)
                edits[_JOB + 5 * job + 2] = 1 + draw(10)
            if shift % 3 == 1:
                edits[_RATE + draw(16)] = None  # Equipment outage.
        for key, value in edits.items():
            state[key] = value

        # Each line card has an end time plus finish and slack for each job.
        requests = []
        for offset in range(5):
            line = (shift * 3 + revised + offset) % 8
            requests.append(_FINISH + 10 * line + 9)
            for job in range(10 * line, 10 * line + 10):
                requests.extend((_FINISH + job, _SLACK + job))
        frames.append((edits, tuple(requests)))
    return initial, _SLACK + 80, _garments, frames


def cases(seed: int) -> dict[str, tuple]:
    draw = _draw(seed)
    return {"desk-assembly-quotes": _desks(draw), "garment-shift-plans": _plans(draw)}
