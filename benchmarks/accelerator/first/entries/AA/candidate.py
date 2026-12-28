"""Rank repeated items by scanning a bounded number of winning levels."""


def _take(seq, value, winners, k):
    """Append positions of value in order, stopping once k are known."""
    start = 0
    find = seq.index
    try:
        while len(winners) < k:
            pos = find(value, start)
            winners.append(pos)
            start = pos + 1
    except ValueError:
        return False
    return True


def _ordered(values, k):
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _full(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    if 8 * k <= len(values):
        winners = []
        if _take(values, max(values), winners, k):
            return tuple(winners)
    return _ordered(values, k)


def _sparse(items, table, k):
    expand = not k or 8 * k > len(items)
    constant = len(table) == 1
    if expand and not constant and 8 * len(table) <= len(items):
        constant = min(table.values()) == max(table.values())
    if constant:
        if k:
            return tuple(range(k))
        return (table[items[0]],) * len(items)
    if expand:
        return _full(tuple(map(table.__getitem__, items)), k)
    if k == 1:
        # Dictionary order is the order of first occurrences in this frame.
        return (items.index(max(table, key=table.__getitem__)),)

    keys = sorted(table, key=table.__getitem__, reverse=True)
    if table[keys[0]] == table[keys[-1]]:
        return tuple(range(k))
    winners = []
    values = None
    i = 0
    for _ in range(3):
        key = keys[i]
        level = table[key]
        i += 1
        if i < len(keys) and table[keys[i]] == level:
            # Different source keys tied. Merge their positions in input order.
            if values is None:
                values = tuple(map(table.__getitem__, items))
            while i < len(keys) and table[keys[i]] == level:
                i += 1
            done = _take(values, level, winners, k)
        else:
            done = _take(items, key, winners, k)
        if done:
            return tuple(winners)

    if values is None:
        values = tuple(map(table.__getitem__, items))
    return _ordered(values, k)


def _watched(score, item, fields, used):
    def read(name):
        used.add(name)
        return fields[name]

    return score(item, read)


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    track = bool(initial) and len(frames) > 1
    previous = None
    old = None
    reads = {}
    answers = []
    for changes, items in frames:
        touched = ()
        if changes:
            touched = set()
            for name, value in changes:
                if fields[name] != value:
                    fields[name] = value
                    touched.add(name)

        same = items == previous
        if same and not touched:
            answers.append(answers[-1])
            continue
        if same:
            table = old
        elif len(items) >= 8:
            table = dict.fromkeys(items)
            if 2 * len(table) > len(items):
                table = None
        else:
            table = None

        if table is None:
            reads = {}
            if initial:
                values = tuple(post(score(x, fields.__getitem__)) for x in items)
            else:
                values = tuple(map(post, map(score, items)))
            answer = _full(values, k)
        elif track:
            traces = reads if same else {}
            unchanged = same
            for x in table:
                used = reads.get(x)
                if used is not None and used.isdisjoint(touched):
                    if same:
                        continue
                    table[x] = old[x]
                else:
                    used = set()
                    value = post(_watched(score, x, fields, used))
                    if table[x] != value:
                        unchanged = False
                    table[x] = value
                traces[x] = used
            reads = traces
            answer = answers[-1] if unchanged else _sparse(items, table, k)
        else:
            for x in table:
                if initial:
                    table[x] = post(score(x, fields.__getitem__))
                elif old and x in old:
                    table[x] = old[x]
                else:
                    table[x] = post(score(x))
            answer = _sparse(items, table, k)

        answers.append(answer)
        previous, old = items, table
    return tuple(answers)
