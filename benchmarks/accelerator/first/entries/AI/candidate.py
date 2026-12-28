"""First-job reuse of distinct inputs and field-dependent batch replies."""

from itertools import chain
from operator import itemgetter


def _finish(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k * 16 < len(values):
        from heapq import nlargest
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _gather(table, items):
    if len(items) > 1:
        return itemgetter(*items)(table)
    if items:
        return (table[items[0]],)
    return ()


def _fill(table, score, post, fields):
    # Reuse the key index as storage. Overwrite every value on each miss.
    if fields is None:
        for x in table:
            table[x] = post(score(x))
    else:
        for x in table:
            table[x] = post(score(x, fields.__getitem__))


def _index(items, count):
    if count >= 8:
        table = dict.fromkeys(items)
        if 3 * len(table) <= 2 * count:
            return table
    return None


def _batch(items, table, score, post, fields, k):
    if table is not None:
        if k and len(table) == 1:
            return tuple(range(k))
        _fill(table, score, post, fields)
        if len(table) == 1:
            return (table[items[0]],) * len(items)
        values = _gather(table, items)
    elif fields is None:
        values = tuple(map(post, map(score, items)))
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    return _finish(values, k)


def _constant(frames, score, post, fields, k):
    # Count each distinct order once, even if bursts interrupt a repeating job.
    orders = dict.fromkeys(items for _, items in frames)
    if len(orders) == 1:
        items = frames[0][1]
        reply = _batch(items, _index(items, len(items)), score, post, fields, k)
        return (reply,) * len(frames)

    table = _index(chain.from_iterable(orders), sum(map(len, orders)))
    if table is not None:
        _fill(table, score, post, fields)
    for items in orders:
        if table is not None:
            orders[items] = _finish(_gather(table, items), k)
        else:
            orders[items] = _batch(items, None, score, post, fields, k)
    return tuple(orders[items] for _, items in frames)


class _Observed(dict):
    """A batch records each field's value on first use."""

    __slots__ = ("state",)

    def __missing__(self, name):
        value = self.state[name]
        self[name] = value
        return value


def _changing(frames, score, post, state, k):
    # Only recurring orders need a read trace or a replay slot.
    plans = {}
    for _, items in frames:
        plans[items] = items in plans

    current = state.items()
    output = []
    previous = None
    for changes, items in frames:
        if not changes and items == previous:
            output.append(output[-1])
            continue
        state.update(changes)
        previous = items
        plan = plans[items]
        if not plan:
            table = _index(items, len(items))
            output.append(_batch(items, table, score, post, state, k))
            continue
        if plan is True:
            table = _index(items, len(items))
            saved = []
            plans[items] = table, saved
        else:
            table, saved = plan
            if saved[0][0] <= current:
                output.append(saved[0][1])
                continue
            if len(saved) == 2 and saved[1][0] <= current:
                saved.reverse()
                output.append(saved[0][1])
                continue

        reads = _Observed()
        reads.state = state
        reply = _batch(items, table, score, post, reads, k)
        # Keep the first or last reused version across a run of misses.
        entry = reads.items(), reply
        if len(saved) < 2:
            saved.append(entry)
        else:
            saved[1] = entry
        output.append(reply)
    return tuple(output)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = None
    if initial:
        fields = dict(initial)
        if any(frames[i][0] for i in range(1, len(frames))):
            return _changing(frames, score, post, fields, k)
        fields.update(frames[0][0])
    if len(frames) == 1:
        items = frames[0][1]
        return (_batch(items, _index(items, len(items)), score, post, fields, k),)
    return _constant(frames, score, post, fields, k)
