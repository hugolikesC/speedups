"""A pricing worksheet for planning a website content rebuild."""

from operator import itemgetter
from random import Random


# Input columns for 96 bundles, three hourly rates, six recipes of three
# role times each, eight section reserves and a project spending limit.
PLAN, FIXED, HOURLY, RECIPE, RESERVE, LIMIT = 96, 192, 288, 291, 309, 317

# Question blocks. The two unit columns have six cells each. Bundle columns
# have 96 cells and section columns have eight cells.
UNIT_TIME, UNIT_PRICE = 0, 6
EFFORT, ESTIMATE, CHARGE = 12, 108, 204
TIME, SUBTOTAL, BUFFER, TOTAL = 300, 308, 316, 324
MINUTES, QUOTE, LEFT, STATUS = 332, 333, 334, 335


def _compute(q, read, ask):
    if q < EFFORT:
        start = RECIPE + 3 * (q % 6)
        if q < UNIT_PRICE:
            return read(start) + read(start + 1) + read(start + 2)
        cost = 0
        for role in range(3):
            minutes = read(start + role)
            if minutes:
                cost += minutes * read(HOURLY + role)
        return (cost + 30) // 60

    if q < TIME:
        column, row = divmod(q - EFFORT, 96)
        pages = read(row)
        if not pages:
            return 0
        if column == 0:
            return pages * ask(UNIT_TIME + read(PLAN + row))
        if column == 1:
            return pages * ask(UNIT_PRICE + read(PLAN + row))
        override = read(FIXED + row)
        return ask(ESTIMATE + row) if override is None else override

    if q < BUFFER:
        source = EFFORT if q < SUBTOTAL else CHARGE
        first = source + 12 * ((q - TIME) % 8)
        return sum(ask(i) for i in range(first, first + 12))
    if q < TOTAL:
        section = q - BUFFER
        rate = read(RESERVE + section)
        return (ask(SUBTOTAL + section) * rate + 5000) // 10000 if rate else 0
    if q < MINUTES:
        section = q - TOTAL
        return ask(SUBTOTAL + section) + ask(BUFFER + section)
    if q == MINUTES:
        return sum(ask(TIME + i) for i in range(8))
    if q == QUOTE:
        return sum(ask(TOTAL + i) for i in range(8))
    if q == LEFT:
        return read(LIMIT) - ask(QUOTE)
    return "over" if ask(LEFT) < 0 else "within"


class _Sheet:
    """Maintain a flat answer array and a reverse index by work recipe."""

    def __init__(self, initial):
        self.data = list(initial)
        self.cells = [0] * (STATUS + 1)
        self.users = [set() for _ in range(6)]
        for row, plan in enumerate(initial[PLAN:FIXED]):
            self.users[plan].add(row)
        self._refresh(set(range(96)), set(range(8)), True)

    def _refresh(self, rows, sections, reprice):
        x, a = self.data, self.cells
        if reprice:
            edit, design, review = x[HOURLY:RECIPE]
            for plan in range(6):
                i = RECIPE + 3 * plan
                e, d, r = x[i:i + 3]
                minutes = e + d + r
                price = (e * edit + d * design + r * review + 30) // 60
                if a[plan] != minutes or a[UNIT_PRICE + plan] != price:
                    a[plan] = minutes
                    a[UNIT_PRICE + plan] = price
                    rows.update(self.users[plan])

        for row in rows:
            pages, plan, fixed = x[row], x[PLAN + row], x[FIXED + row]
            effort = pages * a[plan]
            estimate = pages * a[UNIT_PRICE + plan]
            charge = fixed if pages and fixed is not None else estimate
            section = row // 12
            time_delta = effort - a[EFFORT + row]
            cost_delta = charge - a[CHARGE + row]
            a[EFFORT + row] = effort
            a[ESTIMATE + row] = estimate
            a[CHARGE + row] = charge
            a[TIME + section] += time_delta
            a[MINUTES] += time_delta
            if cost_delta:
                a[SUBTOTAL + section] += cost_delta
                sections.add(section)

        # Round the reserve on the final section subtotal, never on the delta.
        for section in sections:
            net = a[SUBTOTAL + section]
            fee = (net * x[RESERVE + section] + 5000) // 10000
            a[BUFFER + section] = fee
            a[QUOTE] += net + fee - a[TOTAL + section]
            a[TOTAL + section] = net + fee
        a[LEFT] = x[LIMIT] - a[QUOTE]
        a[STATUS] = "within" if a[LEFT] >= 0 else "over"

    def apply(self, edits, requests):
        if edits:
            rows, sections = set(), set()
            reprice = False
            for i, value in edits.items():
                old = self.data[i]
                if type(old) is type(value) and old == value:
                    continue
                self.data[i] = value
                if i < HOURLY:
                    row = i % 96
                    rows.add(row)
                    if PLAN <= i < FIXED:
                        self.users[old].remove(row)
                        self.users[value].add(row)
                elif i < RESERVE:
                    reprice = True
                elif i < LIMIT:
                    sections.add(i - RESERVE)
            self._refresh(rows, sections, reprice)
        if len(requests) > 1:
            return itemgetter(*requests)(self.cells)
        return (self.cells[requests[0]],) if requests else ()


def special(initial, count, compute):
    """This specialist implements the worksheet directly, with no callback calls."""
    return _Sheet(initial)


def cases(seed: int) -> dict[str, tuple]:
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    pages = [1 + draw(15) if draw(6) else 0 for _ in range(96)]
    plans = [draw(6) for _ in range(96)]
    fixed = [5000 * draw(31) if not draw(9) else None for _ in range(96)]
    rates = [6000 + 50 * draw(41), 9500 + 50 * draw(41), 4500 + 50 * draw(31)]
    # Transfer, copy edit, rewrite, layout, illustration and long form.
    recipes = [8, 0, 2, 20, 0, 5, 50, 0, 12, 10, 30, 6, 5, 45, 8, 90, 20, 18]
    reserves = [250 * draw(7) for _ in range(8)]
    initial = tuple(pages + plans + fixed + rates + recipes + reserves + [5000000])

    summary = (QUOTE, LEFT, STATUS, MINUTES)
    overview = summary + tuple(range(TIME, MINUTES))
    book = summary + tuple(range(EFFORT))
    frames = []
    for section in range(8):
        first = 12 * section
        row = first + draw(12)
        next_row = first + (row + 1) % 12
        plan = (plans[row] + 1 + draw(5)) % 6
        qty = 2 + draw(14)
        role = draw(3)
        if section in (2, 6):
            saved = {HOURLY + role: 5000 + 100 * draw(60)}
        else:
            saved = {RECIPE + 3 * plan + role: 5 * draw(11)}

        # A pinned bundle, its visible peers and the section's totals.
        grid = summary + (CHARGE + row, TIME + section, SUBTOTAL + section,
                          BUFFER + section, TOTAL + section)
        grid += tuple(column + i for i in range(first, first + 12)
                      for column in (EFFORT, ESTIMATE, CHARGE))
        frames.extend((
            ({}, grid),
            ({row: qty}, grid),
            ({PLAN + row: plan}, grid),
            ({FIXED + row: 5000 * draw(31)}, grid),
            ({next_row: 0}, grid),
            (saved, ()),  # Save the rate card before reopening it.
            ({}, book),
            ({row: qty + 1}, grid),
            ({FIXED + row: None}, grid),
            ({RESERVE + section: 250 * draw(7)}, grid),
            ({next_row: 1 + draw(10)}, grid),
            ({}, overview),
        ))
    return {"content-rebuild": (initial, STATUS + 1, _compute, frames)}
