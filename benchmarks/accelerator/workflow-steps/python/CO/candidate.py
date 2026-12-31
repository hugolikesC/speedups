"""Sum deterministic walks with shared runs and a weighted ancestor lookup."""


def _single(nxt, cost, state, steps):
    """Find a cycle from a moving checkpoint without an index."""
    total = 0
    width = 1
    while width <= steps:
        anchor, before = state, total
        for taken in range(1, width + 1):
            total += cost[state]
            state = nxt[state]
            if state == anchor:
                laps, steps = divmod(steps - taken, taken)
                total += laps * (total - before)
                break
        else:
            steps -= width
            width *= 2
            continue
        break
    for _ in range(steps):
        total += cost[state]
        state = nxt[state]
    return state, total


class _Run:
    """A contiguous path of newly discovered states in the flattened arrays."""

    __slots__ = ("base", "cut", "price", "ring", "parent", "jump", "width")

    def __init__(self, start, end, link, owners, sums):
        # From flat position i the walk takes base-i steps and costs
        # price-sums[i] to reach the chosen return to the cycle entrance.
        if link >= start:
            self.cut = 0
            self.base = end
            self.price = sums[end]
            self.ring = (link, end - link, sums[end] - sums[link])
            self.parent = self.jump = None
            self.width = 0
            return

        parent = owners[link]
        self.parent = parent
        self.cut = parent.base - link
        self.base = end + self.cut
        self.price = sums[end] + parent.price - sums[link]
        self.ring = parent.ring

        # If two consecutive jumps cover equally many runs, merge them
        # with the new parent edge. Otherwise store just the parent edge.
        upper = parent.jump
        if upper is not None and parent.width == upper.width:
            self.jump = upper.jump
            self.width = 1 + 2 * parent.width
        else:
            self.jump = parent
            self.width = 1


def solve(nxt, cost, queries):
    """Return the final state and signed departure cost of each walk in order."""
    if not queries:
        return ()
    if len(queries) == 1:
        start, steps = queries[0]
        return (_single(nxt, cost, start, steps),)
    n = len(nxt)
    cutoff = max(6, min(512, 2 * n // len(queries)))
    seen = None
    states = []
    sums = [0]
    owners = []
    results = []
    for start, steps in queries:
        if not steps:
            results.append((start, 0))
            continue
        if steps == 1:
            results.append((nxt[start], cost[start]))
            continue
        if nxt[start] == start:
            results.append((start, cost[start] * steps))
            continue
        if steps <= cutoff:
            state = start
            total = 0
            for _ in range(steps):
                total += cost[state]
                state = nxt[state]
            results.append((state, total))
            continue

        if seen is None:
            seen = [-1] * n
        pos = seen[start]
        if pos < 0:
            pos = len(states)
            state = start
            total = sums[-1]
            while seen[state] < 0:
                seen[state] = len(states)
                states.append(state)
                total += cost[state]
                sums.append(total)
                state = nxt[state]
            end = len(states)
            run = _Run(pos, end, seen[state], owners, sums)
            if end == pos + 1:
                owners.append(run)
            else:
                owners.extend([run] * (end - pos))
        else:
            run = owners[pos]

        depth = run.base - pos - steps
        if depth > run.cut:
            # The endpoint is still within the starting run.
            target = pos + steps
            total = sums[target] - sums[pos]
        elif depth <= 0:
            # This walk has reached the reference return to the cycle.
            entry, period, lap = run.ring
            turns, rest = divmod(-depth, period)
            target = entry + rest
            total = run.price - sums[pos] + turns * lap + sums[target] - sums[entry]
        else:
            # Remaining depths strictly decrease across earlier runs.
            # Skip a block only if its endpoint is still above the target.
            ancestor = run.parent
            while ancestor.cut >= depth:
                jump = ancestor.jump
                ancestor = jump if jump.cut >= depth else ancestor.parent
            target = ancestor.base - depth
            total = run.price - sums[pos] - ancestor.price + sums[target]
        results.append((states[target], total))
    return tuple(results)
