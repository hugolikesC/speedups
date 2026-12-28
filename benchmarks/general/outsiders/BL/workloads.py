"""Ordered width-dependent parts for batches of made-to-measure cabinets."""

from operator import itemgetter
from random import Random


_SIDES = (15, 18, 22)
_SIZES = (3, 6, 3, 3, 3, 2)


def label():
    return ('Cut cabinet parts for fit-outs using a common construction standard',
            'Cut short custom cabinet orders with changing sliding-door hardware')


def _tracks(model):
    parts = []
    for side, thickness in enumerate(_SIDES):
        tests = ((0, side), (3, 2))
        trim = -2 * thickness - (1, 3, 5)[model]
        code = 50 + 3 * model
        parts.append((tests, (code, trim)))
        parts.append((tests, (code + 1, trim)))
        if model == 2:
            parts.append((tests, (code + 2, trim - 2)))
    return tuple(parts)


def _catalog(model):
    rules = []
    for side, thickness in enumerate(_SIDES):
        # Identical stock for the top and bottom.
        rules.extend([(((0, side),), (10 + side, -2 * thickness))] * 2)
    rules.append((((2, 1),), (20, -2)))
    for side, thickness in enumerate(_SIDES):
        rules.extend([(((0, side), (2, 2)), (21, -2 * thickness))] * 2)
    for side, thickness in enumerate(_SIDES):
        for count in range(1, 6):
            shelf = (((0, side), (1, count)), (30 + side, -2 * thickness - 2))
            rules.extend([shelf] * count)
    for side, thickness in enumerate(_SIDES):
        rules.append((((0, side), (3, 1)), (40, -2 * thickness - 2)))

    position = len(rules)
    rules.extend(_tracks(model))
    rules.append((((4, 1),), (60, -4)))
    for side, thickness in enumerate(_SIDES):
        rules.append((((0, side), (4, 2)), (61, -2 * thickness)))
    for side, thickness in enumerate(_SIDES):
        rules.append((((0, side), (5, 1)), (70, -2 * thickness - 24)))
    return tuple(rules), position


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def orders(custom):
        model = pick(3)
        rules, position = _catalog(model)
        batches = []
        for lot in range(24 if custom else 6):
            start, count, insert = 0, 0, ()
            if lot and (custom or lot == 3):
                start = position
                count = len(_tracks(model))
                model = (model + 1 + pick(2)) % 3
                insert = _tracks(model)

            records = []
            if not custom:
                side, back, base, light = pick(3), pick(3), pick(3), pick(2)
            for _ in range(4 if custom else 24):
                if custom:
                    side, back, base, light = pick(3), pick(3), pick(3), pick(2)
                    front = 2
                else:
                    front = pick(3)
                fields = bytes((side, pick(6), back, front, base, light))
                records.append((fields, 460 + pick(741)))
            batches.append((start, count, insert, tuple(records)))
        return 'paint', _SIZES, rules, tuple(batches)

    return {'ordinary': orders(False), 'adverse': orders(True)}


def _compile(rules):
    # Each consecutive run tests the same columns in the same order.
    groups = []
    previous = None
    for tests, action in rules:
        columns = tuple(i for i, _ in tests)
        if columns != previous:
            lookup = {}
            groups.append((itemgetter(*columns) if columns else None, lookup))
            previous = columns
        key = tests[0][1] if len(tests) == 1 else tuple(v for _, v in tests)
        lookup.setdefault(key, []).append(action)
    return groups


def special(payload):
    """Select a cut list by configuration and size its parts for each width."""
    app, _, initial, batches = payload
    if app != 'paint':
        raise ValueError('cut lists use paint rules')
    rules = list(initial)
    groups = None
    plans = {}
    answers = []
    for pos, remove, insert, records in batches:
        if remove or insert:
            rules[pos:pos + remove] = insert
            groups = None
            plans.clear()
        if groups is None and records:
            groups = _compile(rules)
        for fields, width in records:
            plan = plans.get(fields)
            if plan is None:
                plan = []
                for select, table in groups:
                    key = select(fields) if select is not None else ()
                    plan.extend(table.get(key, ()))
                plans[fields] = plan
            parts = []
            for code, adjustment in plan:
                length = width + adjustment
                parts.append((code, length if length > 0 else 1))
            answers.append(tuple(parts))
    return tuple(answers)
