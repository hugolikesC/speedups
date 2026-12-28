"""Share post calls across field changes and resolve tied leaders in input order."""

from heapq import nlargest
from itertools import chain, compress, islice
from operator import itemgetter


def _constant(row):
    return row[0] == row[-1] and row.count(row[0]) == len(row)


def _gather(table, keys):
    if len(keys) > 1:
        return itemgetter(*keys)(table)
    return (table[keys[0]],) if keys else ()


def _classes(rows):
    if len(rows) == 1:
        keys = set(rows[0])
        return keys if len(keys) < len(rows[0]) else None
    keys = set(chain.from_iterable(rows))
    return keys if len(keys) < sum(map(len, rows)) else None


def _epochs(initial, frames, k):
    # Score a group before advancing the private state to the next version.
    state = dict(initial)
    rows = []
    for changes, items in frames:
        if changes and any(state[name] != value for name, value in changes):
            if rows:
                yield state, rows
                rows = []
            state.update(changes)
        # In ranking mode an empty row denotes a proven tie at every position.
        rows.append(() if k and _constant(items) else items)
    if rows:
        yield state, rows


def _scores(score, state, keys):
    if state:
        return tuple(score(key, state.__getitem__) for key in keys)
    return tuple(map(score, keys))


def _ordered(rows, plans, table, post):
    answers = []
    for row, plan in zip(rows, plans):
        values = _gather(table, row) if table else map(post, row)
        if plan is None:
            answers.append(tuple(values))
        else:
            # Restore repeated sources only after applying both stages.
            keys, requests = plan
            final = dict(zip(keys, values))
            answers.extend(_gather(final, items) for items in requests)
    return tuple(answers)


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if _constant(values):
        return tuple(range(k))
    positions = range(len(values))
    if 12 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _ranked(rows, table, post, k):
    leaders = None
    if table and len(table) <= max(map(len, rows)):
        best = max(table.values())
        leaders = {key for key, value in table.items() if value == best}
        if len(leaders) == len(table):
            return (tuple(range(k)),) * len(rows)

    answers = []
    previous = None
    for row in rows:
        if not row:
            answer = tuple(range(k))
        elif row == previous:
            answer = answers[-1]
        else:
            answer = ()
            if leaders and len(leaders) * len(row) >= k * len(table):
                # Only k actual occurrences of global winners justify stopping.
                hits = compress(range(len(row)), map(leaders.__contains__, row))
                answer = tuple(islice(hits, k))
            if len(answer) < k:
                values = _gather(table, row) if table else tuple(map(post, row))
                answer = _rank(values, k)
        answers.append(answer)
        previous = row
    return tuple(answers)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1:
        changes, items = frames[0]
        if not items:
            return ((),)
        if _constant(items):
            if k:
                return (tuple(range(k)),)
            state = dict(initial)
            state.update(changes)
            value = score(items[0], state.__getitem__) if state else score(items[0])
            return ((post(value),) * len(items),)

    rows = []
    plans = []
    for state, requests in _epochs(initial, frames, k):
        distinct = _classes(requests)
        if distinct is None:
            rows.extend(_scores(score, state, items) for items in requests)
            if not k:
                plans.extend([None] * len(requests))
        else:
            keys = tuple(distinct)
            raw = _scores(score, state, keys)
            if k:
                lookup = dict(zip(keys, raw))
                rows.extend(_gather(lookup, items) for items in requests)
            else:
                rows.append(raw)
                plans.append((keys, requests))

    # Drop constant score rows before building the job-wide post table.
    if k:
        for i, row in enumerate(rows):
            if row and _constant(row):
                rows[i] = ()
    distinct = _classes(rows)
    table = {key: post(key) for key in distinct} if distinct else None
    if k:
        return _ranked(rows, table, post, k)
    if table and len(table) == 1:
        value, = table.values()
        return tuple((value,) * len(items) for _, items in frames)
    return _ordered(rows, plans, table, post)
