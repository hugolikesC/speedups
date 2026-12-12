"""Two synthetic planning tools with conditional renewable supply choices."""

from random import Random


# 96 solar canopies, 24 wind allocations, 8 battery carts.
_SOURCES = 128
_LOADS = 256
_PRIMARY = 128
_FINAL = 224
_DISTRICT = 320


def _route(q, read, ask):
    if q < _SOURCES:
        return read(_SOURCES + q) if read(q) else None

    if q < _FINAL:
        site = q - _PRIMARY
        need = read(_LOADS + site)
        for source in (site, 96 + site // 4):
            capacity = ask(source)
            if capacity is not None and capacity >= need:
                return source
        return None

    if q < _DISTRICT:
        site = q - _FINAL
        primary = ask(_PRIMARY + site)
        if primary is not None:
            return primary
        cart = 120 + site // 12
        capacity = ask(cart)
        if capacity is not None and capacity >= read(_LOADS + site):
            return cart
        return None

    start = 12 * (q - _DISTRICT)
    return sum(ask(_FINAL + i) is not None for i in range(start, start + 12))


def _parks(rng):
    # Each location is a separate proposal for the same pop-up event.
    forecasts = ([rng.randint(3, 14) for _ in range(96)]
                 + [rng.randint(9, 15) for _ in range(24)]
                 + [rng.randint(5, 10) for _ in range(8)])
    initial = tuple([1] * _SOURCES + forecasts + [rng.randint(5, 12) for _ in range(96)])
    frames = []
    for district in rng.sample(range(8), 8):
        site = 12 * district + rng.randrange(12)
        wind, cart = 96 + site // 4, 120 + district
        need = rng.randint(6, 8)
        load, solar, reserve = _LOADS + site, _SOURCES + site, _SOURCES + cart

        # Neighbourhood totals, map pins and a detail card for the selected site.
        visible = [(district + i) % 8 for i in range(rng.randint(5, 6))]
        totals = tuple(_DISTRICT + d for d in visible)
        pins = tuple(_FINAL + 12 * d + i for d in visible for i in range(12))
        screen = totals + pins + (_PRIMARY + site, _FINAL + site)
        frames.extend([
            ({}, screen),
            ({load: need, solar: need}, screen),  # Test exact capacity.
            ({site: 0}, screen),
            ({solar: need - 1}, screen),       # Forecast revised while offline.
            ({wind: 0, reserve: need - 1}, screen),
            ({reserve: need}, ()),             # Update arrives between views.
            ({site: 1}, screen),               # Canopy alone still falls short.
            ({load: need + 1}, screen),
            ({wind: 1}, screen),
            ({solar: need + 2}, screen),
            ({load: initial[load], solar: initial[solar], reserve: initial[reserve]}, screen),
        ])
    return initial, _DISTRICT + 8, _route, frames


# Four group switches precede 16 six-field project records.
_PROJECTS = 16
_WIDTH = 49  # Budgets from 0 to 48 units.
_PLANS = 2 * _PROJECTS


def _benefit(q, read, ask):
    if q < _PLANS:
        # A project can operate at full service or on a smaller portable pack.
        project, mode = divmod(q, 2)
        base = 4 + 6 * project
        enabled = base + 3 if mode else project // 4
        if read(base) and read(enabled):
            return read(base + 1 + 3 * mode)
        return None

    project, budget = divmod(q - _PLANS, _WIDTH)
    if not budget:
        return 0
    # Skip, or fund exactly one mode. Each choice consumes the project.
    best = ask(q - _WIDTH) if project else 0
    for mode in (0, 1):
        cost = ask(2 * project + mode)
        if cost is not None and cost <= budget:
            score = read(4 + 6 * project + 2 + 3 * mode)
            if project:
                score += ask(q - _WIDTH - cost)
            best = max(best, score)
    return best


def _proposals(rng):
    data = [1] * 4
    for _ in range(_PROJECTS):
        # Enrolled, full cost and value, pack available, pack cost and value.
        data.extend((int(rng.randrange(10) != 0), rng.randint(4, 10), rng.randint(9, 24),
                     int(rng.randrange(4) != 0), rng.randint(1, 3), rng.randint(1, 8)))
    return tuple(data)


def _curves(rng):
    # Two panels compare a shortlist with the complete programme.
    limit = rng.randint(30, 48)
    requests = []
    for length in (rng.randint(9, 15), _PROJECTS):
        first = _PLANS + (length - 1) * _WIDTH
        requests.extend(first + b for b in range(0, limit + 1, 2))
        requests.append(first + limit)  # Separate headline at the proposed budget.
    return tuple(requests)


def _grants(rng):
    initial = _proposals(rng)
    frames = []
    for day in range(20):
        opening = dict(enumerate(_proposals(rng))) if day else {}
        frames.append((opening, _curves(rng)))

        # An outage and revised energy estimates change the feasible plans.
        group = rng.randrange(4)
        costs = {group: 0}
        for i in rng.sample(range(_PROJECTS), 10):
            costs[4 + 6 * i + 1] = rng.randint(4, 10)
        frames.append((costs, _curves(rng)))

        # New attendance estimates and deployment of portable kits.
        updates = {}
        for i in range(_PROJECTS):
            base = 4 + 6 * i
            updates[base + 2] = rng.randint(9, 24)
            updates[base + 5] = rng.randint(1, 8)
            if i // 4 == group:
                updates[base + 3] = 1
        frames.append((updates, _curves(rng)))

        restored = {group: 1}
        for i in rng.sample(range(_PROJECTS), 3):
            restored[4 + 6 * i] = rng.randrange(2)
        frames.append((restored, _curves(rng)))
    return initial, _PLANS + _WIDTH * _PROJECTS, _benefit, frames


def cases(seed: int) -> dict[str, tuple]:
    return {
        "park-power-options": _parks(Random(seed)),
        "renewable-event-budget": _grants(Random(seed)),
    }
