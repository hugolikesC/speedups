"""Lazy existential maintenance with reusable negative certificates."""


def _probe(kind, cells, row, used):
    if kind == "automaton":
        state = 0
        for symbol in row:
            key = 16 * state + symbol
            used.add(key)
            state = cells[key]
        return bool(state & 1)
    if kind == "schedule":
        finish = 0
        for job, release, due in row:
            used.add(job)
            finish = max(finish, release) + cells[job]
            if finish > due:
                return False
        return True
    inside = False
    x, y = cells[row[-1]]
    for key in row:
        used.add(key)
        u, v = cells[key]
        inside ^= _cross(x, y, u, v, True)
        x, y = u, v
    return inside


def _sparse(kind, initial, rows, edits):
    """General form. Retire one proof by unregistering its actual reads."""
    cells = list(initial)
    users = {}
    support = [None] * len(rows)
    queue = list(range(len(rows) - 1, -1, -1))
    winner = None
    ordered = kind == "schedule"
    out = []
    for key, value in edits:
        old = cells[key]
        cells[key] = value
        if key in users and old != value:
            keep_failures = ordered and value > old
            if keep_failures:
                victims = (winner,) if winner in users[key] else ()
            else:
                # Retire the whole bucket, including its old allocation.
                victims = users.pop(key)
            for i in victims:
                if ordered and i == winner and not keep_failures:
                    users[key] = {i}
                    continue
                for j in support[i]:
                    if j == key and not keep_failures:
                        continue
                    users[j].remove(i)
                    if not users[j]:
                        del users[j]
                support[i] = None
                queue.append(i)
                if i == winner:
                    winner = None
        while winner is None and queue:
            i = queue.pop()
            keys = set()
            if _probe(kind, cells, rows[i], keys):
                winner = i
            support[i] = keys
            for j in keys:
                if j in users:
                    users[j].add(i)
                else:
                    users[j] = {i}
        out.append(winner is not None)
    return tuple(out)


def _binary(cells, words, edits, symbols):
    """Compile a small assignment space into one edit transition per key/value."""
    size = 1 << (2 * len(symbols))
    full = (1 << size) - 1
    states = tuple(range(size))
    columns = [0] * len(cells)
    update = [(states, states)] * len(cells)
    current = 0
    bit = 1
    for symbol in symbols:
        for key in (symbol, symbol + 16):
            # Column pattern has alternating zero and one runs of length bit.
            columns[key] = full ^ (full // ((1 << bit) + 1))
            update[key] = (tuple(s & ~bit for s in states),
                           tuple(s | bit for s in states))
            if cells[key] & 1:
                current |= bit
            bit <<= 1
    accepted = 0
    for word in words:
        state = 0
        for c in word:
            zero = columns[c]
            state = zero ^ (state & (zero ^ columns[c + 16]))
        accepted |= state
        if accepted == full:
            return (True,) * len(edits)
    replies = tuple(bool(accepted & (1 << s)) for s in states)
    out = []
    append = out.append
    for key, value in edits:
        current = update[key][value & 1][current]
        append(replies[current])
    return tuple(out)


def _words(table, words, edits):
    if len(table) == 32:
        symbols = set().union(*words)
        if len(symbols) <= 3 and len(edits) >= 1 << (2 * len(symbols)):
            return _binary(table, words, edits, symbols)
    if len(words) > 128 or len(table) > 32 * sum(map(len, words)):
        return _sparse("automaton", table, words, edits)

    # Each attempt gets a fresh bit, so a retired path never wakes its word.
    # A bounded epoch avoids growing a bit per edit forever.
    cells = list(table)
    wake = [0] * len(table)
    queue = list(reversed(words))
    issued = []
    live = winner = 0
    answer = False
    limit = max(32, 2 * len(words))
    out = []
    append = out.append
    for key, value in edits:
        if cells[key] != value:
            cells[key] = value
            hit = wake[key] & live
            if hit:
                live ^= hit
                winner &= live
                while hit:
                    token = hit & -hit
                    queue.append(issued[token.bit_length() - 1])
                    hit ^= token
        if not winner and queue:
            if len(issued) + len(queue) > limit:
                # Reissue only when work is pending. Fresh searches will also
                # cover the rows whose old negative certificates were dropped.
                wake = [0] * len(table)
                live = 0
                issued.clear()
                queue = list(reversed(words))
            while queue:
                word = queue.pop()
                token = 1 << len(issued)
                issued.append(word)
                live |= token
                state = 0
                for symbol in word:
                    edge = 16 * state + symbol
                    wake[edge] |= token
                    state = cells[edge]
                if state & 1:
                    winner = token
                    break
            answer = bool(winner)
        append(answer)
    return tuple(out)


def _plans(durations, plans, edits):
    # Static job positions allow permanent bits. Consume each dependency on
    # a decrease, retaining the positive proof until an increase can hurt it.
    cells = list(durations)
    wake = [0] * len(cells)
    pending = (1 << len(plans)) - 1
    winner = 0
    answer = False
    out = []
    append = out.append
    for key, value in edits:
        old = cells[key]
        cells[key] = value
        readers = wake[key]
        if readers:
            if value < old:
                wake[key] = readers & winner
                pending |= readers ^ wake[key]
            elif value > old and winner & readers:
                pending |= winner
                winner = 0
        if not winner and pending:
            while pending:
                token = pending & -pending
                pending ^= token
                finish = 0
                for job, ready, due in plans[token.bit_length() - 1]:
                    wake[job] |= token
                    if finish < ready:
                        finish = ready
                    finish += cells[job]
                    if finish > due:
                        break
                else:
                    winner = token
                    break
            answer = bool(winner)
        append(answer)
    return tuple(out)


def _cross(x, y, u, v, positive):
    if y <= 0 < v:
        return (x * v > u * y) == positive
    if v <= 0 < y:
        return (x * v < u * y) == positive
    return False


def _rings(points, rings, edits):
    # Omit edges proved irrelevant for the entire batch. Grow the sparse
    # side to include every point that can enter it on any supplied edit.
    side = {i for i, (x, _) in enumerate(points) if x <= 0}
    positive = len(side) * 2 > len(points)
    if positive:
        side = set(range(len(points))) - side
        side.update(k for k, (x, _) in edits if x > 0)
    else:
        side.update(k for k, (x, _) in edits if x <= 0)
    if not side:
        return (False,) * len(edits)

    # A shared undirected edge broadcasts its parity change to every ring
    # using it an odd number of times. Reverse traversals cancel too.
    masks = {}
    bit = 1
    for ring in rings:
        if side.isdisjoint(ring):
            continue
        a = ring[-1]
        for b in ring:
            if a != b and (a in side or b in side):
                edge = (a, b) if a < b else (b, a)
                masks[edge] = masks.get(edge, 0) ^ bit
            a = b
        bit <<= 1
    parity = 0
    graph = [None] * len(points)
    for (a, b), mask in masks.items():
        if not mask:
            continue
        x, y = points[a]
        u, v = points[b]
        if _cross(x, y, u, v, positive):
            parity ^= mask
        if graph[a] is None:
            graph[a] = []
        if graph[b] is None:
            graph[b] = []
        graph[a].append((b, mask))
        graph[b].append((a, mask))

    cells = list(points)
    answer = bool(parity)
    out = []
    append = out.append
    for key, value in edits:
        edges = graph[key]
        if edges and cells[key] != value:
            x, y = cells[key]
            u, v = value
            cells[key] = value
            for b, mask in edges:
                p, q = cells[b]
                if _cross(x, y, p, q, positive) != _cross(u, v, p, q, positive):
                    parity ^= mask
            answer = bool(parity)
        append(answer)
    return tuple(out)


def improved(payload):
    kind, cells, candidates, edits = payload
    if not edits:
        return ()
    if not candidates:
        return (False,) * len(edits)
    if kind == "automaton":
        return _words(cells, candidates, edits)
    if len(candidates) > 128:
        return _sparse(kind, cells, candidates, edits)
    if kind == "schedule":
        return _plans(cells, candidates, edits)
    if kind == "coverage":
        return _rings(cells, candidates, edits)
    raise ValueError(kind)
