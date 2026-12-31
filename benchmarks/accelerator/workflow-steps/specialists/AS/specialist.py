"""Exact skips through the repeating, greedily wrapped bulletin."""


def _long(nxt, cost, queries):
    """All walks reach a cycle. Follow only the routes in this batch."""
    routes = [None] * len(nxt)
    answers = []
    for x, steps in queries:
        known = routes[x]
        if known is None:
            trail = []
            while routes[x] is None:
                # Only the current unfinished trail has integer marks.
                routes[x] = len(trail)
                trail.append(x)
                x = nxt[x]
            known = routes[x]
            if type(known) is int:
                cycle = trail[known:]
                prefix = [0]
                for v in cycle:
                    prefix.append(prefix[-1] + cost[v])
                distance = charge = 0
            else:
                distance, charge, cycle, prefix = known

            # For a new cycle this deliberately includes the closing
            # edge. No departure repeats before reaching this anchor.
            for v in reversed(trail):
                distance += 1
                charge += cost[v]
                routes[v] = distance, charge, cycle, prefix
        else:
            distance, charge, cycle, prefix = known
        turns, offset = divmod(steps - distance, len(cycle))
        answers.append((cycle[offset], charge + turns * prefix[-1] + prefix[offset]))
    return tuple(answers)


def _trace(nxt, cost, queries, answers, start, head):
    """Index just this orbit, stopping early on a finite short request."""
    limit = queries[head][1]
    index = answers[head]
    while index is not None:
        if queries[index][1] > limit:
            limit = queries[index][1]
        index = answers[index]

    # Each loop visits the final 46 words. For a smaller bulletin watch
    # every word, since a single line can cross the seam more than once.
    threshold = len(nxt) - 46
    marks = {}
    words = []
    sums = []
    x = start
    total = 0
    while len(words) < limit:
        if x >= threshold:
            if x in marks:
                entry = marks[x]
                period = len(words) - entry
                lap = total - sums[entry]
                break
            marks[x] = len(words)
        words.append(x)
        sums.append(total)
        total += cost[x]
        x = nxt[x]
    words.append(x)
    sums.append(total)
    size = len(words)
    while head is not None:
        steps = queries[head][1]
        previous = answers[head]
        if steps < size:
            answers[head] = words[steps], sums[steps]
        else:
            laps, rem = divmod(steps - entry, period)
            target = entry + rem
            answers[head] = words[target], sums[target] + laps * lap
        head = previous


def _index(nxt, cost, queries, answers, heads):
    """Handle many starts in a bulletin longer than any single line."""
    n = len(nxt)
    cut = n - 1
    while nxt[cut - 1] < cut - 1:
        cut -= 1

    # The wrapped starts form [cut, n). All other transitions increase
    # the word index, so a descending pass gives the next wrapping start.
    path = [0] * n
    first = [-1] * n
    for x in range(cut, n):
        path[x] = x
    for x in range(cut - 1, -1, -1):
        y = nxt[x]
        path[x] = path[y]
        first[y] = x
    # In the order cut,...,n-1,0,...,cut-1 the endpoints never decrease.
    # Write in reverse order so first[y] begins the whole incoming run.
    for x in range(n - 1, cut - 1, -1):
        first[nxt[x]] = x

    # The graph of wrapping starts has at most 46 vertices. Pick a single
    # edge to remove on each of its cycles, hence on each original cycle.
    owner = {}
    roots = []
    for start in range(cut, n):
        x = start
        while x not in owner:
            owner[x] = start
            x = path[nxt[x]]
        if owner[x] == start:
            roots.append(x)

    # Reuse the wrap table as a stack indexed by distance to the cut.
    charges = [0] * n
    pending = []
    for root in roots:
        cycle, prefix = [], []
        x = nxt[root]
        lap = 0
        while True:
            cycle.append(x)
            prefix.append(lap)
            lap += cost[x]
            if x == root:
                break
            x = nxt[x]
        period = len(cycle)

        pending.append((root, 0, 0))
        while pending:
            x, depth, total = pending.pop()
            while True:
                if depth:
                    # Schedule the next predecessor before ignoring the
                    # removed edge. Its position can be inside a run.
                    peer = x + 1
                    if peer == n:
                        peer = 0
                    if nxt[peer] == nxt[x]:
                        pending.append((peer, depth, total))
                    if x == root:
                        break
                path[depth] = x
                total += cost[x]
                charges[depth] = total
                index = heads.get(x)
                while index is not None:
                    steps = queries[index][1]
                    previous = answers[index]
                    if steps <= depth:
                        target = depth - steps
                        answers[index] = path[target], total - charges[target]
                    else:
                        laps, rem = divmod(steps - depth - 1, period)
                        answers[index] = cycle[rem], total + laps * lap + prefix[rem]
                    index = previous
                x = first[x]
                if x < 0:
                    break
                depth += 1


def solve(nxt, cost, queries):
    """Return the next unread word and net pixel adjustment for each skip."""
    if not queries:
        return ()
    n = len(nxt)
    if n > 46 and len(queries) > 2 and all(k >= n for _, k in queries):
        return _long(nxt, cost, queries)
    answers = [None] * len(queries)
    heads = {}
    work = 0
    for i, (word, steps) in enumerate(queries):
        if steps == 0:
            answers[i] = queries[i]
        elif steps == 1:
            answers[i] = nxt[word], cost[word]
        elif steps <= 10:
            total = 0
            for _ in range(steps):
                total += cost[word]
                word = nxt[word]
            answers[i] = word, total
        else:
            # Link all outstanding requests for a word in their output slots.
            answers[i] = heads.get(word)
            heads[word] = i
            work += steps
    if heads:
        if n <= 46 or len(heads) <= 2 or work <= n:
            for word, index in heads.items():
                _trace(nxt, cost, queries, answers, word, index)
        else:
            _index(nxt, cost, queries, answers, heads)
    return tuple(answers)
