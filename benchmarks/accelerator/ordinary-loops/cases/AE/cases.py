"""Calls that depend on Python binding arguments before a loop starts."""


def panel_width(n):
    total = 0
    for i in range(n):
        total += 8 + 3 * i
    return total


def weekly_savings(n, deposit=12, increase=2):
    total = 0
    for i in range(n):
        total += deposit + increase * i
    return total


def print_run(pages, unit_cost, *, copies=1):
    total = 0
    for i in range(pages):
        total += unit_cost * copies
    return total


def event_catering(days=3, *, adults, children=0):
    total = 0
    for i in range(days):
        total += 14 * adults + 8 * children
    return total


def sample_weights(start, /, stop=10, step=2):
    total = 0
    for i in range(start, stop, step):
        total += i * i
    return total


def room_quote(rooms, /, **rates):
    total = 0
    for i in range(rooms):
        total += rates["rooms"] + rates["linen"]
    return total


def seed_trays(rows=4, pots=6):
    total = 0
    for i in range(rows):
        total += pots
    return total


def cases():
    yield panel_width, (6,), {}
    yield panel_width, (), {"n": 6}
    yield panel_width, (0,), {"n": 0}
    yield panel_width, (), {}
    yield panel_width, (2,), {"width": 1}

    yield weekly_savings, (5,), {}
    yield weekly_savings, (), {"increase": 4, "n": 5}
    yield weekly_savings, (5,), {"increase": -1, "deposit": 20}
    yield weekly_savings, (5, 0), {"increase": 3}
    yield weekly_savings, (0, 12), {"deposit": 12}
    yield weekly_savings, (5, 3, 1), {"increase": 2}
    yield weekly_savings, (), {"deposit": 2, "increase": 5}
    yield weekly_savings, (3, 4, 1, 0), {}

    yield print_run, (), {"unit_cost": 5, "pages": 7}
    yield print_run, (7,), {"copies": 2, "unit_cost": 5}
    yield print_run, (7, 5, 2), {}
    yield print_run, (0,), {"copies": 2}
    yield print_run, (3, 5), {"unit_cost": 7}

    yield event_catering, (), {"adults": 3}
    yield event_catering, (), {"children": 4, "days": 2, "adults": 1}
    yield event_catering, (0,), {"children": 4}
    yield event_catering, (2, 3), {"children": 1}

    yield sample_weights, (1,), {}
    yield sample_weights, (7,), {"step": -2, "stop": 0}
    yield sample_weights, (), {"start": 1, "stop": 7}
    yield sample_weights, (1,), {"start": 4}
    yield sample_weights, (1,), {"step": 0}
    yield sample_weights, (1, 10), {"stop": 10, "step": 0}

    # The positional room count and the rate named rooms can coexist.
    yield room_quote, (4,), {"rooms": 25, "linen": 3}
    yield room_quote, (), {"rooms": 25, "linen": 3}

    yield seed_trays, (), {}
    yield seed_trays, (), {"pots": 0}
    yield seed_trays, (), {"rows": 0, "pots": None}
    yield seed_trays, (), {"rows": 1, "pots": None}
