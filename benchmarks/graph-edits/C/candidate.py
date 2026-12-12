"""Incremental evaluation with bounded masks and a heap of nonempty blocks."""

from heapq import heappop, heappush
from operator import itemgetter


# The highest occupied bit is the earliest operation in this block.
_WIDTH = 512
_TOP = (0,) + tuple(1 << i for i in range(_WIDTH))


def _queue(groups, waiting, agenda):
    for block, mask in groups:
        prior = waiting[block]
        if prior:
            waiting[block] = prior | mask
        else:
            waiting[block] = mask
            heappush(agenda, block)


def _replay(plan, values):
    # For one and two arguments keep literal indices. For larger arities
    # b is an itemgetter that preserves order and repeated arguments.
    for i, fn, a, b, _, _, _ in plan:
        if b is None:
            values[i] = fn(values[a])
        elif a is None:
            values[i] = fn(*b(values))
        else:
            values[i] = fn(values[a], values[b])


class _Graph:
    __slots__ = ("_values", "_ops", "_start", "_waiting", "_pick", "_answer",
                 "_plan", "_stride", "_offset", "_hot", "_threshold")

    def __init__(self, initial, nodes, targets):
        m = len(initial)
        stop = max(m, max(targets, default=-1) + 1)
        values = [None] * stop
        values[:m] = initial
        ops = [0] * stop
        distant = [None] * stop
        wanted = bytearray(stop)
        for i in targets:
            wanted[i] = 1

        # Visit consumers before producers. Use each slot as a mask until
        # we know all its consumers, then replace it by its instruction.
        plan = []
        blocks = (stop - m + _WIDTH - 1) // _WIDTH
        for block in range(blocks - 1, -1, -1):
            base = m + block * _WIDTH
            end = base + _WIDTH
            # Inputs can seed the first block directly.
            cutoff = base if block else 0
            for i in range(min(end, stop) - 1, base - 1, -1):
                if not (ops[i] or distant[i] or wanted[i]):
                    continue
                fn, parents = nodes[i - m]
                if not parents:
                    values[i] = fn()
                    ops[i] = None
                    continue
                if len(parents) == 1:
                    a, b = parents[0], None
                elif len(parents) == 2:
                    a, b = parents
                else:
                    a, b = None, itemgetter(*parents)
                ops[i] = (i, fn, a, b, ops[i], distant[i], wanted[i])
                plan.append(ops[i])
                bit = _TOP[end - i]
                for p in parents:
                    if p >= cutoff:
                        ops[p] = ops[p] | bit if ops[p] else bit
                    else:
                        # Reverse traversal makes equal block IDs consecutive.
                        groups = distant[p]
                        if groups is None:
                            distant[p] = [(block, bit)]
                        elif groups[-1][0] == block:
                            groups[-1] = (block, groups[-1][1] | bit)
                        else:
                            groups.append((block, bit))
        for i in range(m):
            if ops[i] or distant[i]:
                ops[i] = ops[i], distant[i], wanted[i]
            else:
                # Share a descriptor for inputs without live consumers.
                ops[i] = (0, None, 1) if wanted[i] else (0, None, 0)
        del distant, wanted
        plan.reverse()
        _replay(plan, values)
        if len(targets) > 1:
            self._pick = itemgetter(*targets)
        elif targets:
            self._pick = lambda vals: (vals[targets[0]],)
        else:
            self._pick = lambda vals: ()
        self._answer = self._pick(values)
        self._start = m + _WIDTH
        self._waiting = [0] * blocks
        self._values = values
        self._ops = ops
        self._plan = plan
        self._threshold = max(32, (len(plan) * 2 + 2) // 3)
        self._stride = max(1, (len(plan) + 7) // 8)
        self._offset = 0
        self._hot = None

    def _dense(self):
        # Sample for the next decision only. This frame recomputes every
        # live nonconstant operation and always gathers all target positions.
        plan = self._plan
        values = self._values
        sample = plan[self._offset::self._stride]
        self._offset = (self._offset + 1) % self._stride
        previous = [values[op[0]] for op in sample]
        _replay(plan, values)
        moved = 0
        for op, old in zip(sample, previous):
            new = values[op[0]]
            if type(new) is not type(old) or new != old:
                moved += 1
        if moved * 2 < len(sample):
            self._hot = None
        self._answer = self._pick(values)
        return self._answer

    def apply(self, edits):
        if not edits:
            return self._answer
        ops = self._ops
        values = self._values
        touched = False
        sources = []
        for i, new in edits.items():
            old = values[i]
            if old is new or (type(old) is type(new) and old == new):
                continue
            values[i] = new
            mask, groups, target = ops[i]
            if mask or groups:
                sources.append(i)
            if target:
                touched = True

        if not sources:
            if touched:
                self._answer = self._pick(values)
            return self._answer

        if self._hot is not None:
            minimum, anchor = self._hot
            if len(sources) >= minimum and (anchor is None or anchor in sources):
                return self._dense()

        waiting = self._waiting
        agenda = []
        pending = 0
        for i in sources:
            mask, groups, _ = ops[i]
            pending = pending | mask if pending else mask
            if groups:
                _queue(groups, waiting, agenda)

        changed = 0
        end = self._start
        top = _TOP
        while True:
            while pending:
                pos = pending.bit_length()
                # Shared singleton masks often let us skip a wide XOR.
                pending = 0 if pending is top[pos] else pending ^ top[pos]
                i, fn, a, b, mask, groups, target = ops[end - pos]
                if b is None:
                    new = fn(values[a])
                elif a is None:
                    new = fn(*b(values))
                else:
                    new = fn(values[a], values[b])
                old = values[i]
                if old is new or (type(old) is type(new) and old == new):
                    continue
                values[i] = new
                changed += 1
                if target:
                    touched = True
                if mask:
                    pending = pending | mask if pending else mask
                if groups:
                    _queue(groups, waiting, agenda)
            if not agenda:
                break
            block = heappop(agenda)
            end = self._start + block * _WIDTH
            pending = waiting[block]
            waiting[block] = 0

        if changed >= self._threshold:
            # A single broad source must participate again. Otherwise
            # require at least half as many changed sources, and at least two.
            if len(sources) == 1:
                self._hot = 1, sources[0]
            else:
                self._hot = max(2, (len(sources) + 1) // 2), None
        if touched:
            self._answer = self._pick(values)
        return self._answer


def make(initial, nodes, targets):
    """Prepare one graph and compute its initial target values."""
    return _Graph(initial, nodes, targets)
