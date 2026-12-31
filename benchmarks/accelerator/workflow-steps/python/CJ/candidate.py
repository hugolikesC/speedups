"""Exact weighted walks with a call-local index of forward paths."""


def _single(nxt, cost, state, steps):
    """Walk bounded blocks until an anchor repeats, using constant storage."""
    total = 0
    width = 1
    while steps:
        anchor = state
        before = total
        count = min(steps, width)
        for distance in range(1, count + 1):
            total += cost[state]
            state = nxt[state]
            if state == anchor:
                laps, rest = divmod(steps - distance, distance)
                total += laps * (total - before)
                for _ in range(rest):
                    total += cost[state]
                    state = nxt[state]
                return state, total
        steps -= count
        width *= 2
    return state, total


class _Run:
    """A consecutive block of new states ending at a cycle or an older block."""

    __slots__ = ("stop", "tail", "balance", "cycle", "parent", "jump", "span")

    def __init__(self, stop, join, prefix, owners):
        self.stop = stop
        if join >= len(owners):
            # The repeated state is inside this block. Cut the cycle just
            # before that state, so all paths use the same accounting point.
            self.cycle = join, stop - join, prefix[stop] - prefix[join]
            self.tail = 0
            self.balance = prefix[stop]
            self.parent = self.jump = None
            self.span = 0
            return

        parent = owners[join]
        self.parent = parent
        self.cycle = parent.cycle
        # Steps from the end of this block to the common cycle cut.
        self.tail = parent.stop - join + parent.tail
        # For any i in this block, balance - prefix[i] pays to that cut.
        self.balance = prefix[stop] + parent.balance - prefix[join]

        # One skip link per block. Fuse two equal spans and this new edge.
        # Otherwise fall back to the immediate parent.
        if parent.span and parent.span == parent.jump.span:
            self.jump = parent.jump.jump
            self.span = 2 * parent.span + 1
        else:
            self.jump = parent
            self.span = 1


def solve(nxt, cost, queries):
    """Return (next state, total charged) pairs in the supplied order."""
    count = len(queries)
    if not count:
        return ()
    answers = [None] * count
    budget = len(nxt) // count
    literal_limit = max(8, min(budget, 64))
    where = None

    for slot, (start, steps) in enumerate(queries):
        if steps == 0:
            answers[slot] = queries[slot]
            continue
        second = nxt[start]
        if steps == 1:
            answers[slot] = second, cost[start]
            continue
        third = nxt[second]
        if steps == 2:
            answers[slot] = third, cost[start] + cost[second]
            continue
        if third == second:
            answers[slot] = second, cost[start] + (steps - 1) * cost[second]
            continue
        if third == start:
            laps, odd = divmod(steps, 2)
            answers[slot] = (second if odd else start,
                             laps * (cost[start] + cost[second]) + odd * cost[start])
            continue
        if steps <= literal_limit:
            state = third
            total = cost[start] + cost[second]
            for _ in range(2, steps):
                total += cost[state]
                state = nxt[state]
            answers[slot] = state, total
            continue

        # Across all sparse walks this budget permits at most n steps.
        # A single request can always use the constant-space cycle detector.
        if count == 1 or (steps <= budget and (where is None or where[start] < 0)):
            answers[slot] = _single(nxt, cost, start, steps)
            continue
        if where is None:
            where = [-1] * len(nxt)
            states = []
            prefix = [0]
            owners = []

        pos = where[start]
        if pos < 0:
            pos = len(states)
            state = start
            total = prefix[-1]
            while where[state] < 0:
                where[state] = len(states)
                states.append(state)
                total += cost[state]
                prefix.append(total)
                state = nxt[state]
            run = _Run(len(states), where[state], prefix, owners)
            owners.extend([run] * (run.stop - pos))
        else:
            run = owners[pos]

        target = pos + steps
        if target < run.stop:
            answers[slot] = states[target], prefix[target] - prefix[pos]
            continue

        left = run.tail - (target - run.stop)
        total = run.balance - prefix[pos]
        if left <= 0:
            entry, period, gain = run.cycle
            laps, remainder = divmod(-left, period)
            dest = entry + remainder
            total += laps * gain + prefix[dest] - prefix[entry]
        else:
            # The endpoint is in an older block, left steps before the cut.
            # Tail lengths strictly decrease along the parent chain.
            ancestor = run.parent
            while left <= ancestor.tail:
                jump = ancestor.jump
                ancestor = jump if left <= jump.tail else ancestor.parent
            dest = ancestor.stop - (left - ancestor.tail)
            total -= ancestor.balance - prefix[dest]
        answers[slot] = states[dest], total
    return tuple(answers)
