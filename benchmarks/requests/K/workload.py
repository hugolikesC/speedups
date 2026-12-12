"""Two dashboards whose tiles depend on the active view and current data."""
from random import Random


# Eight product queues of ten tickets, routed to six response teams.
_TEAMS = 6
_TICKETS = 80
_RECORDS = 4 + 2 * _TEAMS
_MARGIN = _TEAMS
_PRIORITY = _MARGIN + _TICKETS
_VISIBLE = _PRIORITY + _TICKETS
_CARD = _VISIBLE + _TICKETS
_BADGE = _CARD + _TICKETS
_TOTAL = _BADGE + 8
_LEVELS = ("routine", "watch", "urgent", "critical")


def _desk(q, read, ask):
    if q < _MARGIN:
        temporary = read(4 + _TEAMS + q)
        return read(4 + q) if temporary is None else temporary
    if q < _BADGE:
        layer, ticket = divmod(q - _MARGIN, _TICKETS)
        base = _RECORDS + 6 * ticket
        if layer == 0:
            limit = ask(read(base))  # policy follows the assigned team
            if read(base + 1) == "plus":
                limit //= 2
            return limit - read(base + 2)
        if layer == 1:
            override = read(base + 4)
            if override is not None:
                return override
            margin = ask(_MARGIN + ticket)
            boost = 2 if margin < 0 else 1 if margin <= 15 else 0
            return min(3, read(base + 3) + boost)
        if layer == 2:
            team = read(0)
            if team is not None and team != read(base):
                return None
            state = read(base + 5)
            if state == "closed" or (state == "held" and read(1) == "active"):
                return None
            level = ask(_PRIORITY + ticket)
            return level if level >= read(2) else None
        level = ask(_VISIBLE + ticket)
        if level is None:
            return None
        title = f"T{ticket + 1:03d} · {_LEVELS[level]}"
        if read(3) == "detail":
            title += f" · {ask(_MARGIN + ticket):+d} min"
        return title

    if q < _TOTAL:
        first = _VISIBLE + 10 * (q - _BADGE)
        return sum(1 for p in range(first, first + 10) if ask(p) in (2, 3))
    return sum(ask(p) for p in range(_BADGE, _TOTAL))


def _ticket(rng):
    return (rng.randrange(_TEAMS), rng.choice(("standard", "standard", "plus")),
            rng.randrange(5, 151), rng.randrange(3),
            rng.choice((None, None, None, None, 0, 2, 3)),
            rng.choice(("open", "open", "open", "open", "held", "closed")))


def _triage(rng):
    initial = (None, "active", 0, "detail", 60, 45, 120, 90, 30, 75)
    initial += (None,) * _TEAMS
    initial += tuple(v for _ in range(_TICKETS) for v in _ticket(rng))
    frames = []
    for tick in range(108):
        edits = {}
        if tick:
            for _ in range(rng.randrange(1, 4)):
                base = _RECORDS + 6 * rng.randrange(_TICKETS)
                field = rng.choice((0, 2, 2, 2, 3, 4, 5))
                edits[base + field] = _ticket(rng)[field]
            if tick % 15 == 0:
                edits[4 + _TEAMS + rng.randrange(_TEAMS)] = rng.choice((None, 45, 90))
            if tick % 12 == 0:  # switch between saved views
                edits[0] = rng.randrange(_TEAMS) if tick % 36 == 12 else None
                edits[1] = rng.choice(("active", "backlog"))
                edits[2] = rng.randrange(3)
                edits[3] = rng.choice(("compact", "detail"))

        if tick % 6 == 0:
            width = rng.choice((20, 30, 40))
            first = 10 * rng.randrange(1 + (_TICKETS - width) // 10)
            pin = first + rng.randrange(width)
        # The pinned inspector keeps its raw detail even under a filter.
        page = range(_CARD + first, _CARD + first + width)
        requests = (_TOTAL, *range(_BADGE, _TOTAL), *page,
                    _CARD + pin, _MARGIN + pin, _PRIORITY + pin)
        frames.append((edits, () if tick % 36 == 17 else requests))
    return initial, _TOTAL + 1, _desk, frames


# Thirty-six campaigns in six portfolios. Each week stores phone and desktop
# visit/order pairs per campaign. Week zero is the earliest comparison period.
_N = 36
_CURRENT = 4 * _N
_PREVIOUS = 5 * _N
_CHANGE = 6 * _N
_SCORE = 7 * _N
_TILE = 8 * _N
_LEADER = 9 * _N
_FEATURE = _LEADER + 6
_CONTROLS = ((1, 2, 3), (0, 1, 2), ("visits", "orders", "rate"),
             (0, 500, 1500, 3000), ("level", "gains", "losses"), ("plain", "compare"))


def _campaign(q, read, ask):
    if q < _CURRENT:
        # Layers 0 and 1 select the current visits and orders. Layers 2 and
        # 3 make the same selections for the previous week.
        layer, item = divmod(q, _N)
        week = read(0) - layer // 2
        base = 6 + (week * _N + item) * 4 + layer % 2
        device = read(1)
        if device == 2:
            return read(base) + read(base + 2)
        return read(base + 2 * device)
    item = q % _N
    if q < _CHANGE:
        first = item if q < _PREVIOUS else 2 * _N + item
        metric = read(2)
        if metric == "orders":
            return ask(first + _N)
        visits = ask(first)
        if metric == "visits":
            return visits
        if not visits:
            return None
        return (10000 * ask(first + _N) + visits // 2) // visits
    if q < _SCORE:
        value = ask(_CURRENT + item)
        if value is None:
            return None
        old = ask(_PREVIOUS + item)
        return None if old is None else value - old
    if q < _TILE:
        floor = read(3)
        if floor and ask(item) < floor:
            return None
        view = read(4)
        if view == "level":
            return ask(_CURRENT + item)
        change = ask(_CHANGE + item)
        if change is None:
            return None
        score = change if view == "gains" else -change
        return score if score > 0 else None
    if q < _LEADER:
        if ask(_SCORE + item) is None:
            return None
        value = ask(_CURRENT + item)
        rate = read(2) == "rate"
        text = f"{value // 100}.{value % 100:02d}%" if rate else f"{value:,}"
        if read(5) == "compare":
            diff = ask(_CHANGE + item)
            suffix = " bp" if rate else ""
            delta = "n/a" if diff is None else f"{diff:+,}{suffix}"
            text += f" ({delta})"
        return f"C{item + 1:02d} · {text}"
    if q < _FEATURE:
        start = 6 * (q - _LEADER)
        leader, best = None, -1
        for candidate in range(start, start + 6):
            score = ask(_SCORE + candidate)
            if score is not None and score > best:
                leader, best = candidate, score
        return leader
    leader = ask(_LEADER + q - _FEATURE)
    return None if leader is None else ask(_TILE + leader)


def _explorer(rng):
    data = [3, 2, "rate", 0, "level", "compare"]
    for _ in range(4 * _N * 2):
        visits = rng.randrange(100, 5001) if rng.randrange(10) else 0
        data.extend((visits, visits * rng.randrange(5, 121) // 1000))
    initial = tuple(data)
    frames = []
    first, width = 0, 18
    for tick in range(120):
        edits = {}
        if tick:
            # A visit to the next portfolio or a new analytical selection.
            control = rng.choice((0, 0, 1, 1, 2, 2, 3, 4, 4, 5, None, None))
            if control is None:
                width = rng.choice((12, 18, 24))
                first = 6 * rng.randrange(1 + (_N - width) // 6)
            else:
                options = _CONTROLS[control]
                edits[control] = rng.choice([v for v in options if v != data[control]])
            if rng.randrange(3) == 0:  # late traffic, sometimes for a hidden period
                pos = 6 + 2 * rng.randrange(4 * _N * 2)
                more = rng.randrange(5, 101)
                edits[pos] = data[pos] + more
                edits[pos + 1] = data[pos + 1] + rng.randrange(1 + more // 5)
            for slot, value in edits.items():
                data[slot] = value

        focus = first + rng.randrange(width)
        tiles = range(_TILE + first, _TILE + first + width)
        ranks = range(_SCORE + first, _SCORE + first + width) if data[4] != "level" else ()
        requests = (*range(_FEATURE, _FEATURE + 6), *tiles, *ranks,
                    _CURRENT + focus, _PREVIOUS + focus, _CHANGE + focus, _TILE + focus)
        frames.append((edits, requests))
    return initial, _FEATURE + 6, _campaign, frames


def cases(seed: int) -> dict[str, tuple]:
    """Return independent, deterministic streams of ticket and campaign queries."""
    return {"ticket-triage": _triage(Random(seed)),
            "campaign-spotlight": _explorer(Random(seed))}
