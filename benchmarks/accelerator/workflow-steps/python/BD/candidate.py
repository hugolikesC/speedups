"""Exact signed totals for batches of deterministic walks."""


def _isolated(nxt, cost, x, steps):
    """Brent's doubling checkpoints, with the counter at each checkpoint."""
    total = 0
    block = 1
    while steps > 0:
        checkpoint = x
        before = total
        span = min(steps, block)
        for length in range(1, span + 1):
            total += cost[x]
            x = nxt[x]
            if x == checkpoint:
                copies, tail = divmod(steps - length, length)
                total += copies * (total - before)
                for _ in range(tail):
                    total += cost[x]
                    x = nxt[x]
                return x, total
        steps -= span
        block *= 2
    return x, total


class _Run:
    """One new contiguous stretch, ending at a previously recorded state."""

    __slots__ = ("start", "end", "join", "level", "amount", "ring", "pending", "sibling")

    def __init__(self, start, end, join, owner, prefix):
        self.start = start
        self.end = end
        self.join = join
        self.pending = None
        # At recorded index i, level-i steps costing amount-prefix[i]
        # reach the cut just AFTER the first recorded copy of the cycle.
        if join >= start:
            self.level = end
            self.amount = prefix[end]
            self.ring = join, end - join, prefix[end] - prefix[join]
        else:
            parent = owner[join]
            self.level = end + parent.level - join
            self.amount = prefix[end] + parent.amount - prefix[join]
            self.ring = parent.ring


def _resolve(owner, order, prefix, answers):
    """Locate targets that crossed several run boundaries before the cut."""
    forks = [None] * len(order)
    stack = []
    i = 0
    while i < len(order):
        run = owner[i]
        if run.join >= i:
            stack.append(run)
        else:
            run.sibling = forks[run.join]
            forks[run.join] = run
        i = run.end

    # A run overwrites only depths above its attachment. Visit children
    # at deeper attachments first, so shallower siblings need no rollback.
    active = [None] * (len(order) + 1)
    while stack:
        run = stack.pop()
        slot = run.pending
        while slot is not None:
            previous, depth, amount = answers[slot]
            target = active[depth]
            index = target.level - depth
            answers[slot] = order[index], amount - target.amount + prefix[index]
            slot = previous
        low = run.level - run.end + 1
        high = run.level - run.start + 1
        if high == low + 1:
            active[low] = run
        else:
            active[low:high] = [run] * (high - low)
        for i in range(run.end - 1, run.start - 1, -1):
            child = forks[i]
            while child is not None:
                stack.append(child)
                child = child.sibling


def solve(nxt, cost, queries):
    count = len(queries)
    if not count:
        return ()
    if count == 1:
        start, steps = queries[0]
        return (_isolated(nxt, cost, start, steps),)

    answers = [None] * count
    # The separate checkpoint walks together take at most n transitions.
    budget = len(nxt) // count
    where = None
    order = []
    owner = []
    prefix = [0]
    waiting = False
    for slot, (start, steps) in enumerate(queries):
        if steps == 0:
            answers[slot] = start, 0
            continue
        if steps == 1:
            answers[slot] = nxt[start], cost[start]
            continue
        if nxt[start] == start:
            answers[slot] = start, steps * cost[start]
            continue
        if steps <= 4:
            x, total = start, 0
            for _ in range(steps):
                total += cost[x]
                x = nxt[x]
            answers[slot] = x, total
            continue
        if steps <= budget and (where is None or locate(start) is None):
            answers[slot] = _isolated(nxt, cost, start, steps)
            continue

        if where is None:
            if len(nxt) > 16 * count:
                where = {}
                locate = where.get
            else:
                where = [None] * len(nxt)
                locate = where.__getitem__
        i = locate(start)
        if i is None:
            i = len(order)
            x, total = start, prefix[-1]
            join = None
            while join is None:
                where[x] = len(order)
                order.append(x)
                total += cost[x]
                prefix.append(total)
                x = nxt[x]
                join = locate(x)
            run = _Run(i, len(order), join, owner, prefix)
            owner.extend([run] * (run.end - i))
        else:
            run = owner[i]

        end = i + steps
        if end < run.end:
            answers[slot] = order[end], prefix[end] - prefix[i]
        elif end >= run.level:
            cut, period, weight = run.ring
            copies, offset = divmod(end - run.level, period)
            target = cut + offset
            total = run.amount - prefix[i] + copies * weight + prefix[target] - prefix[cut]
            answers[slot] = order[target], total
        else:
            depth = run.level - end
            amount = run.amount - prefix[i]
            parent = owner[run.join]
            target = parent.level - depth
            if target < parent.end:
                answers[slot] = order[target], amount - parent.amount + prefix[target]
            else:
                # Reuse the unfinished answer slots as a linked list.
                answers[slot] = run.pending, depth, amount
                run.pending = slot
                waiting = True

    if waiting:
        del where, locate
        _resolve(owner, order, prefix, answers)
    return tuple(answers)
