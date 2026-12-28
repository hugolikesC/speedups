"""Predict the next short-circuit witness in a stream of independent checks."""

from random import Random


def label():
    return (
        "Check rotating catalog exports for unresolved editorial notes",
        "Clip samples from a rotary inspection path against a convex boundary",
        "Check rolling workshop reservations against maintenance windows",
        "Check unrelated workshop reservations in an unscheduled queue",
    )


def _scanner(payload):
    kind, rules, rows = payload
    if kind == 'notes':
        def find(text, order):
            for i in order:
                if rules[i] in text:
                    return i
    elif kind == 'clip':
        def find(point, order):
            x, y = point
            for i in order:
                a, b, bound = rules[i]
                if a * x + b * y > bound:
                    return i
    elif kind == 'calendar':
        def find(request, order):
            for i in order:
                if rules[i] & request[i]:
                    return i
    else:
        raise ValueError('unknown application')
    return find, list(range(len(rules))), rows


def direct(payload):
    find, order, rows = _scanner(payload)
    return tuple(find(row, order) is None for row in rows)


def strong(payload):
    """Keep every previously observed blocker ahead of all untouched rules."""
    find, order, rows = _scanner(payload)
    hot = [False] * len(order)
    out = []
    for row in rows:
        i = find(row, order)
        out.append(i is None)
        if i is not None and not hot[i]:
            order.remove(i)
            order.insert(0, i)
            hot[i] = True
    return tuple(out)


_BUDGET = 64


def optimized(payload):
    """Use a transition predictor that tolerates one unexpected observation."""
    return _predict(*_scanner(payload))


def _predict(find, order, rows):
    n = len(order)
    successor = [None] * (n + 1)
    previous = n
    credit = 0
    active = False
    pending = None
    out = []
    for row in rows:
        p = successor[previous]
        if active and p and credit == _BUDGET:
            if find(row, (p,)) is not None:
                previous = p
                pending = None
                out.append(False)
                continue
            # The probe passed. Keep every other check in its original order.
            order.pop(p)
            i = find(row, order)
            order.insert(p, p)
            if i is not None and i < p:
                credit = 0
        else:
            i = find(row, order)

        # Here the first original blocker, if any, is known exactly.
        if credit < _BUDGET:
            credit = min(_BUDGET, credit + (n if i is None else i + 1))
        if i is not None and i == p:
            # A match in a normal scan arms the predictor.
            active = True
            previous = i
            pending = None
        elif active and p is not None and pending is None:
            # Advance along the predicted path for one row. This lets an
            # isolated clean row or an extra blocker leave the cycle intact.
            pending = previous, i
            previous = p
        else:
            # Two surprises disarm probing. Learn the observed transitions,
            # discarding the tentative prediction as a source of evidence.
            if pending is not None:
                source, observed = pending
                successor[source] = observed
                previous = n if observed is None else observed
                pending = None
            if previous != n:
                successor[previous] = i
            previous = n if i is None else i
            active = False
        out.append(i is None)
    return tuple(out)


def _permute(values, draw):
    items = list(values)
    for i in range(len(items) - 1, 0, -1):
        j = draw(i + 1)
        items[i], items[j] = items[j], items[i]
    return tuple(items)


def _notes(draw):
    flags = _permute((status + ' ' + field
                      for status in ('missing', 'unverified', 'stale', 'unresolved',
                                     'obsolete', 'incomplete')
                      for field in ('supplier', 'caption', 'translation', 'price',
                                    'description', 'photo', 'category')), draw)
    # Several exporters run in a recurring order. Each has a common warning.
    rotation = list(_permute(flags, draw)[:30])
    parts = ('Finish and dimensions checked against the current product sheet. ',
             'Compare the display sample and the online listing before release. ',
             'Replenishment runs weekly and stock counts refresh each evening. ',
             'The store team supplies the final copy for seasonal ranges. ')
    rows = []
    for batch in range(18):
        if batch == 10:
            rotation[5:10] = reversed(rotation[5:10])
        for flag in rotation:
            issue = draw(100)
            if issue < 4:
                flag = 'ready for review'
            elif issue < 6:
                flag = flags[draw(len(flags))]
            if draw(25) == 0:
                flag += ' and ' + flags[draw(len(flags))]
            body = ''.join(parts[draw(len(parts))] for _ in range(6 + draw(6)))
            rows.append(f'Item {draw(100000)}. {body}Review marked {flag}.')
    return 'notes', flags, tuple(rows)


def _clip(draw):
    # Integer points from a rational parametrization of the unit circle.
    radius, quarter = 10000, 10
    normals = []
    for t in range(quarter):
        d = quarter * quarter + t * t
        x = radius * (quarter * quarter - t * t) // d
        y = radius * 2 * t * quarter // d
        normals.extend(((x, y), (-y, x), (-x, -y), (y, -x)))
    planes = _permute(((a, b, radius * radius) for a, b in normals), draw)
    start = draw(len(normals))
    points = []
    for step in range(400):
        pos = (start + 2 * step) % len(normals)
        # Traverse adjacent angles in the chosen sampling grid.
        x, y = normals[4 * (pos % quarter) + pos // quarter]
        distance = radius + 12 + draw(38)
        if draw(24) == 0:
            distance = radius - 100 - draw(300)
        points.append((x * distance // radius + draw(7) - 3,
                       y * distance // radius + draw(7) - 3))
    return 'clip', planes, tuple(points)


def _calendar(draw, scheduled):
    # An 18-hour production day has 36 half-hour windows, each split into
    # three ten-minute slots. Each workstation has its own route offset.
    period = 36
    offsets = tuple(draw(period) for _ in range(period))
    starts = _permute(range(period), draw)
    busy = tuple(7 << (3 * ((start + off) % period))
                 for start, off in zip(starts, offsets))
    rows = []
    for wave in range(11 * period):
        requests = []
        for offset in offsets:
            window = (wave + offset) % period if scheduled else draw(period)
            if draw(24) == 0:
                window = (window + 1) % period
            requests.append((1 + draw(3)) << (3 * window + draw(2)))
        rows.append(tuple(requests))
    return 'calendar', busy, tuple(rows)


def cases(seed):
    rng = Random(seed)

    def draw(stop):
        return int(rng.random() * stop)

    return {'first': _notes(draw), 'second': _clip(draw),
            'third': _calendar(draw, True), 'adverse': _calendar(draw, False)}
