"""Evaluate fixed triples using exact guards on shared intermediate values."""

from itertools import chain, compress
from operator import is_not, itemgetter, ne


def _fill(tag, rows, state):
    if tag == "path":
        return [f"/{state[a]}/{state[b]}/{state[c]}.html" for a, b, c in rows]
    if tag == "price":
        return [(((state[a] * (10000 - state[b]) + 5000) // 10000)
                 * (10000 + state[c]) + 5000) // 10000 for a, b, c in rows]
    if tag == "openings":
        result = []
        for a, b, c in rows:
            free = state[a] & state[b] & state[c]
            result.append(free & (free >> 1))
        return result
    raise ValueError(tag)


def _fixed_left(tag, rows, frames):
    """Use an invariant prefix of slots to bind the first two arguments."""
    base = frames[0]
    stop = 1 + max(max(map(itemgetter(0), rows)), max(map(itemgetter(1), rows)))
    if stop == len(base):
        return None
    prefix = base[:stop]
    # Require a witnessed edit per block of at most sixteen positions.
    # The exact prefix test, not this density test, authorizes binding.
    probes = [rows[i][2] for i in range(0, len(rows), 16)]
    old = base
    for t in range(1, len(frames)):
        frame = frames[t]
        if frame[:stop] != prefix:
            return None
        for j in probes:
            if frame[j] == old[j]:
                return None
        old = frame

    if tag == "path":
        plan = [(f"/{base[a]}/{base[b]}/", c) for a, b, c in rows]
        return tuple(tuple([f"{head}{state[c]}.html" for head, c in plan])
                     for state in frames)
    if tag == "price":
        plan = [((base[a] * (10000 - base[b]) + 5000) // 10000, c)
                for a, b, c in rows]
        return tuple(tuple([(net * (10000 + state[c]) + 5000) // 10000
                            for net, c in plan]) for state in frames)
    if tag == "openings":
        plan = []
        for a, b, c in rows:
            left = base[a] & base[b]
            plan.append((left & (left >> 1), c))
        return tuple(tuple([mask & state[c] & (state[c] >> 1) for mask, c in plan])
                     for state in frames)
    raise ValueError(tag)


def _prices(rows, frames):
    """Bind one discount per amount slot when the row table permits it."""
    old = frames[0]
    slots = range(len(old))
    rate = [None] * len(old)
    net = [None] * len(old)
    parents = [[] for _ in slots]
    markets = [[] for _ in slots]
    taxed = [[] for _ in slots]
    values = []
    for i, (a, b, c) in enumerate(rows):
        if rate[a] != b:
            if rate[a] is not None:
                return None
            rate[a] = b
            parents[a].append(a)
            if a != b:
                parents[b].append(a)
            net[a] = (old[a] * (10000 - old[b]) + 5000) // 10000
        markets[a].append(i)
        taxed[c].append(i)
        values.append((net[a] * (10000 + old[c]) + 5000) // 10000)

    output = [tuple(values)]
    stream = iter(frames)
    next(stream)
    for state in stream:
        if state == old:
            output.append(output[-1])
            continue
        changed = list(compress(slots, map(ne, state, old)))
        dirty = False
        for j in changed:
            for a in parents[j]:
                amount = (state[a] * (10000 - state[rate[a]]) + 5000) // 10000
                if amount != net[a]:
                    net[a] = amount
                    dirty = True
                    for i in markets[a]:
                        values[i] = (amount * (10000 + state[rows[i][2]]) + 5000) // 10000

        # A changed tax must see every updated net, even for overlapping roles.
        for j in changed:
            if taxed[j]:
                dirty = True
                factor = 10000 + state[j]
                for i in taxed[j]:
                    values[i] = (net[rows[i][0]] * factor + 5000) // 10000
        output.append(tuple(values) if dirty else output[-1])
        old = state
    return tuple(output)


def _replay(tag, rows, frames, fuse):
    """Propagate only effective slot edits. Use a flat refill for dense edits."""
    calendar = tag == "openings"
    slots = range(len(frames[0]))
    n = len(slots)
    middle, tail = n // 2, n - 1
    stream = iter(frames)
    old = next(stream)
    users = None
    if calendar:
        pairs = [v & (v >> 1) if isinstance(v, int) else 0 for v in old]
    if fuse:
        # Expect to need the inverse table. Read each row definition once
        # for both the initial result and its three reverse references.
        users = [[] for _ in slots]
        values = []
        for i, (a, b, c) in enumerate(rows):
            users[a].append(i)
            users[b].append(i)
            users[c].append(i)
            if calendar:
                values.append(pairs[a] & pairs[b] & pairs[c])
            else:
                values.append(f"/{old[a]}/{old[b]}/{old[c]}.html")
    elif calendar:
        values = [pairs[a] & pairs[b] & pairs[c] for a, b, c in rows]
    else:
        values = _fill(tag, rows, old)
    output = [tuple(values)]
    for state in stream:
        if old == state:
            output.append(output[-1])
            continue
        refill = (state[middle] != old[middle] and state[tail] != old[tail] and
                  state[n // 4] != old[n // 4])
        if not refill:
            # Immutable identical objects cannot differ. In the common
            # single-candidate case whole-frame inequality is sufficient.
            changed = list(compress(slots, map(is_not, state, old)))
            if len(changed) > 1:
                changed = [j for j in changed if state[j] != old[j]]
            refill = 3 * len(changed) >= n
        if calendar:
            if refill:
                projected = [v & (v >> 1) if isinstance(v, int) else 0 for v in state]
                if projected == pairs:
                    output.append(output[-1])
                    old = state
                    continue
                pairs = projected
            else:
                edits = []
                for j in changed:
                    v = state[j]
                    mask = v & (v >> 1) if isinstance(v, int) else 0
                    if mask != pairs[j]:
                        pairs[j] = mask
                        edits.append(j)
                changed = edits
        if not refill:
            if not changed:
                output.append(output[-1])
                old = state
                continue
            if users is None:
                users = [[] for _ in slots]
                for i, (a, b, c) in enumerate(rows):
                    users[a].append(i)
                    users[b].append(i)
                    users[c].append(i)
            affected = users[changed[0]]
            if len(changed) > 1:
                affected = affected.copy()
                for j in changed[1:]:
                    affected.extend(users[j])
            if not affected:
                output.append(output[-1])
                old = state
                continue
            refill = len(affected) >= len(rows)
        if refill:
            if calendar:
                values = [pairs[a] & pairs[b] & pairs[c] for a, b, c in rows]
            else:
                values = _fill(tag, rows, state)
        elif calendar:
            for i in affected:
                a, b, c = rows[i]
                values[i] = pairs[a] & pairs[b] & pairs[c]
        elif tag == "path":
            for i in affected:
                a, b, c = rows[i]
                values[i] = f"/{state[a]}/{state[b]}/{state[c]}.html"
        else:
            for i in affected:
                a, b, c = rows[i]
                net = (state[a] * (10000 - state[b]) + 5000) // 10000
                values[i] = (net * (10000 + state[c]) + 5000) // 10000
        old = state
        output.append(tuple(values))
    return tuple(output)


def improved(payload):
    tag, rows, frames = payload
    if not frames:
        return ()
    if not rows:
        return ((),) * len(frames)
    if len(frames) == 1:
        return (tuple(_fill(tag, rows, frames[0])),)

    # Gather the true support before comparing very wide snapshots.
    if len(frames[0]) > 6 * len(rows):
        used = tuple(dict.fromkeys(chain.from_iterable(rows)))
        ids = {j: i for i, j in enumerate(used)}
        rows = tuple((ids[a], ids[b], ids[c]) for a, b, c in rows)
        # itemgetter returns a bare value for a single argument.
        gather = itemgetter(*(used if len(used) > 1 else used * 2))
        frames = tuple(map(gather, frames))

    first, second = frames[0], frames[1]
    x, y = rows[len(rows) // 2][2], rows[-1][2]
    dense = x != y and first[x] != second[x] and first[y] != second[y]
    if dense and len(frames) >= 6:
        bound = _fixed_left(tag, rows, frames)
        if bound is not None:
            return bound
    active = not dense and len(frames) > 2 and first != second
    if tag == "price" and active:
        factored = _prices(rows, frames)
        if factored is not None:
            return factored
    return _replay(tag, rows, frames, active and tag in ("path", "openings"))
