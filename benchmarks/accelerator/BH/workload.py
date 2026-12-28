"""Rank print proposals on a shared publishing production board."""

from random import Random


_TITLES = 20
_PLANS = 8
_K = 8
_CAP = 32
_BOOK_FIELDS = ("orders", "stock", "weekly", "eta", "incoming")
_PLAN_FIELDS = ("mode", "days", "lift")


def label():
    return "Book reprint planning board"


def k():
    return _K


def score(item, read):
    """Copies short at the proposal's deadline, before press rounding."""
    plan, title = divmod(item, _TITLES)
    p = str(plan)
    mode = read("mode_" + p)
    if mode == 0:
        return 0

    t = str(title)
    gap = read("orders_" + t) - read("stock_" + t)
    days = read("days_" + p)
    if mode == 2:
        forecast = read("weekly_" + t) * days * read("lift_" + p)
        gap += (forecast + 699) // 700
    if gap <= 0:
        return 0
    if read("eta_" + t) <= days:
        gap -= read("incoming_" + t)
    return max(0, gap)


def post(value):
    """Lots of fifty copies that fit in the next press slot."""
    return min(_CAP, (value + 49) // 50)


def _positions(items, grades):
    # Expand proposal grades into occurrence order in one byte translation.
    ranked = bytes(items).translate(grades)
    winners = []
    for grade in range(_CAP, -1, -1):
        if grade not in ranked:
            continue
        pos = ranked.find(grade)
        while pos >= 0:
            winners.append(pos)
            if len(winners) == _K:
                return tuple(winners)
            pos = ranked.find(grade, pos + 1)
    return tuple(winners)


def special(payload):
    """Maintain a small grid of plan-by-title grades, then rank occurrences."""
    initial, frames = payload
    books = [[0] * len(_BOOK_FIELDS) for _ in range(_TITLES)]
    plans = [[0] * len(_PLAN_FIELDS) for _ in range(_PLANS)]
    columns = {key: (books, j, True) for j, key in enumerate(_BOOK_FIELDS)}
    columns.update({key: (plans, j, False) for j, key in enumerate(_PLAN_FIELDS)})
    address = {}
    for field, value in initial:
        key, suffix = field.split("_")
        group, j, is_book = columns[key]
        index = int(suffix)
        record = group[index]
        record[j] = value
        address[field] = (record, j, index if is_book else None)

    titles = range(_TITLES)
    dirty = dict.fromkeys(titles)
    terms = [None] * _TITLES
    signatures = [(0, 0)] * _PLANS
    grades = bytearray(256)
    answers = []
    for changes, items in frames:
        for field, value in changes:
            record, j, title = address[field]
            if record[j] != value:
                record[j] = value
                if title is not None:
                    dirty[title] = None

        # Before and after the expected stock delivery, in 1/700 copies.
        for title in dirty:
            orders, stock, weekly, eta, incoming = books[title]
            before = 700 * (orders - stock)
            terms[title] = before, before - 700 * incoming, weekly, eta

        for plan, (mode, days, lift) in enumerate(plans):
            base = plan * _TITLES
            if not mode:
                if signatures[plan] != (0, 0):
                    grades[base:base + _TITLES] = bytes(_TITLES)
                    signatures[plan] = (0, 0)
                continue

            factor = days * lift if mode == 2 else 0
            signature = days, factor
            changed = signature != signatures[plan]
            signatures[plan] = signature
            for title in (titles if changed else dirty):
                before, after, weekly, eta = terms[title]
                gap = (after if eta <= days else before) + weekly * factor
                # Fuse whole-copy and whole-lot ceilings at a common scale.
                lots = (gap + 34999) // 35000 if gap > 0 else 0
                grades[base + title] = _CAP if lots > _CAP else lots
        dirty.clear()
        answers.append(_positions(items, grades))
    return tuple(answers)


def _shuffle(seq, pick):
    for i in range(len(seq) - 1, 0, -1):
        j = pick(i + 1)
        seq[i], seq[j] = seq[j], seq[i]


def _initial(pick, review):
    values = []
    for title in range(_TITLES):
        fields = (150 + pick(650), 150 + pick(850), 30 + pick(260),
                  1 + pick(45), 50 * (1 + pick(15)))
        values.extend((key + "_" + str(title), v) for key, v in zip(_BOOK_FIELDS, fields))
    for plan in range(_PLANS):
        mode = 2 if review or plan < 5 else 1 if plan < 7 else 0
        fields = (mode, 7 + pick(25), 75 + pick(76))
        values.extend((key + "_" + str(plan), v) for key, v in zip(_PLAN_FIELDS, fields))
    return tuple(values)


def _board(pick):
    initial = _initial(pick, False)
    titles = list(range(_TITLES))
    _shuffle(titles, pick)
    # Several desks pin the same proposals. The front list is revised
    # every meeting, while the longer-range lists turn over more slowly.
    desks = []
    for cadence, lo, hi, plans in ((1, 0, 12, (0, 1, 2, 3, 4)),
                                   (2, 4, 17, (2, 3, 4, 5, 6)),
                                   (4, 8, 20, (1, 2, 3, 7)),
                                   (7, 2, 14, (0, 3, 5, 7))):
        deck = [plan * _TITLES + title for title in titles[lo:hi] for plan in plans]
        desks.append((cadence, deck))

    frames = []
    for meeting in range(30):
        changes = {}
        if meeting % 6:
            for _ in range(1 + pick(4)):
                title = titles[pick(6 if pick(4) else _TITLES)]
                key = ("orders", "orders", "weekly", "stock", "incoming")[pick(5)]
                value = 25 + pick(300) if key == "weekly" else 50 + pick(900)
                changes[key + "_" + str(title)] = value
        if meeting and meeting % 5 == 0:
            changes["days_" + str(pick(_PLANS))] = 7 + pick(29)
        if meeting and meeting % 7 == 0:
            changes["mode_" + str(5 + pick(3))] = pick(3)

        items = []
        for cadence, deck in desks:
            if meeting % cadence == 0:
                _shuffle(deck, pick)
            items.extend(deck[:len(deck) - pick(6)])
        frames.append((tuple(changes.items()), tuple(items)))
    return initial, tuple(frames)


def _review(pick):
    # A rolling planning review updates forecasts for the whole list.
    # Each meeting compares a fresh shortlist and some repeated nominations.
    initial = _initial(pick, True)
    frames = []
    for _ in range(36):
        changes = []
        for title in range(_TITLES):
            changes.append(("weekly_" + str(title), 25 + pick(151)))
            changes.append(("orders_" + str(title), 200 + pick(501)))
        for plan in range(_PLANS):
            changes.append(("days_" + str(plan), 7 + pick(16)))
            changes.append(("lift_" + str(plan), 80 + pick(61)))

        options = list(range(_TITLES * _PLANS))
        _shuffle(options, pick)
        items = options[:80 + pick(33)]
        for _ in range(12):
            items.append(options[pick(40)])
        _shuffle(items, pick)
        frames.append((tuple(changes), tuple(items)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    return {"ordinary": _board(pick), "adverse": _review(pick)}
