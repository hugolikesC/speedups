"""Exact walks through shared deterministic paths and cycles."""


class _Run:
    """A contiguous group of new states and its link into an older run."""

    __slots__ = ("end", "delay", "credit", "cycle", "period", "gain", "wrap",
                 "parent", "jump", "span")

    def __init__(self, end, join, parent, prefix):
        self.end = end
        self.parent = parent
        if parent is None:
            self.delay = self.credit = self.span = 0
            self.jump = None
            self.cycle = join
            self.period = end - join
            self.gain = prefix[end] - prefix[join]
            self.wrap = end
            return

        # At the boundary, end-delay and prefix[end]-credit must agree
        # with the same coordinates at the older state's slot.
        self.delay = end - join + parent.delay
        self.credit = prefix[end] - prefix[join] + parent.credit
        self.wrap = parent.wrap
        self.cycle = parent.cycle
        self.period = parent.period
        self.gain = parent.gain

        # A new run plus two equal jump spans makes a larger span.
        # Otherwise start another one-link span.
        mid = parent.jump
        if mid is not None and mid.span == parent.span:
            self.jump = mid.jump
            self.span = 2 * parent.span + 1
        else:
            self.jump = parent
            self.span = 1


def solve(nxt, cost, queries):
    """Return each destination and signed cost after the requested steps."""
    if not queries:
        return ()

    answers = []
    emit = answers.append
    # Spend at most a linear budget on short jobs before indexing. Tiny
    # individual walks also remain cheap if a later query needs the index.
    n = len(nxt)
    budget = 24 + n // 2
    where = None
    sparse_limit = 0
    for start, steps in queries:
        if not steps:
            emit((start, 0))
            continue
        second = nxt[start]
        if steps == 1:
            emit((second, cost[start]))
            continue
        if second == start:
            emit((start, cost[start] * steps))
            continue
        if steps <= 5 or (where is None and steps <= 2048 and steps <= budget):
            budget -= steps
            x, total = second, cost[start]
            for _ in range(steps - 1):
                total += cost[x]
                x = nxt[x]
            emit((x, total))
            continue

        if where is None:
            # A few starts on a large map may reach only a small circuit.
            # Build a dense inverse index at most once, if coverage grows.
            if n >= 2048 and 32 * len(queries) < n:
                sparse_limit = n // 64
                if len(queries) == 1 and 8 * steps <= n:
                    sparse_limit = steps
                where = {}
            else:
                where = [-1] * n
            states = []
            prefix = [0]
            owners = []

        i = where.get(start, -1) if sparse_limit else where[start]
        if i == -1:
            i = len(states)
            x = start
            total = prefix[-1]
            if sparse_limit:
                while len(states) < sparse_limit and x not in where:
                    where[x] = len(states)
                    states.append(x)
                    total += cost[x]
                    prefix.append(total)
                    x = nxt[x]
                if len(states) == sparse_limit:
                    if len(queries) == 1 and steps == sparse_limit:
                        return ((x, total),)
                    sparse_limit = 0
                    where = [-1] * n
                    for slot, state in enumerate(states):
                        where[state] = slot
            if not sparse_limit:
                while where[x] == -1:
                    where[x] = len(states)
                    states.append(x)
                    total += cost[x]
                    prefix.append(total)
                    x = nxt[x]

            end = len(states)
            join = where[x]
            parent = owners[join] if join < i else None
            run = _Run(end, join, parent, prefix)
            if end == i + 1:
                owners.append(run)
            else:
                owners.extend([run] * (end - i))
        else:
            run = owners[i]

        j = i + steps
        if j < run.end:
            emit((states[j], prefix[j] - prefix[i]))
            continue

        # Move to the coordinate system of the first run in this component.
        # Time advances by one per step and potential advances by its cost.
        time = j - run.delay
        base = run.credit - prefix[i]
        if time >= run.wrap:
            turns, phase = divmod(time - run.cycle, run.period)
            j = run.cycle + phase
            emit((states[j], base + prefix[j] + turns * run.gain))
            continue

        # The endpoint lies inside an older run. A jump is safe when even
        # the last slot of the jumped-to run precedes the requested time.
        ancestor = run.parent
        while time + ancestor.delay >= ancestor.end:
            jump = ancestor.jump
            if time + jump.delay >= jump.end:
                ancestor = jump
            else:
                ancestor = ancestor.parent
        j = time + ancestor.delay
        emit((states[j], base + prefix[j] - ancestor.credit))

    return tuple(answers)
