"""Exact reuse between jobs in a pure, layered pipeline. Python 3.10+."""

from dataclasses import dataclass


@dataclass
class Work:
    full: int = 0         # complete passes, including cold starts
    tails: int = 0        # direct passes over a dense suffix
    layers: int = 0       # layers entered for evaluation
    calls: int = 0        # operator invocations
    args: int = 0         # ordered operand slots read
    writes: int = 0       # row slots filled or replaced
    publish: int = 0      # answers copied into output tuple, in slots
    plans: int = 0        # identity guards, including first job
    sources: int = 0      # source value comparisons
    deltas: int = 0       # source indices collected
    tables: int = 0       # indexed layers
    buckets: int = 0      # reverse lists built
    flags: int = 0        # scheduling flags initialized
    edges: int = 0        # reverse entries built
    visits: int = 0       # reverse entries visited while updating
    tests: int = 0        # candidate results compared to cached results
    pushes: int = 0       # new changed indices after result comparisons


def _evaluate(node, previous, work):
    op, inputs = node
    work.calls += 1
    work.args += len(inputs)
    return op(tuple(previous[i] for i in inputs))


def _sweep(plan, source, work, rows, start):
    if start:
        work.tails += 1
    else:
        work.full += 1
    previous = source
    for k in range(start, len(plan)):
        work.layers += 1
        previous = [_evaluate(node, previous, work) for node in plan[k]]
        work.writes += len(previous)
        if rows is not None:
            rows[k] = previous
    work.publish += len(previous)
    return tuple(previous)


def direct(plan, source, work):
    """A fresh pass, keeping only the preceding layer between steps."""
    return _sweep(plan, source, work, None, 0)


class Last:
    """One complete result, with early exit at the first source difference."""

    def __init__(self):
        self.plan = None
        self.work = Work()

    def apply(self, plan, source):
        self.work.plans += 1
        if plan is self.plan and len(source) == len(self.source):
            for i, value in enumerate(source):
                self.work.sources += 1
                if value != self.source[i]:
                    break
            else:
                return self.answer
        self.answer = direct(plan, source, self.work)
        self.plan, self.source = plan, source
        return self.answer


def _index(layer, width, work):
    reverse = [[] for _ in range(width)]
    work.tables += 1
    work.buckets += width
    work.flags += len(layer)
    for j, (_, inputs) in enumerate(layer):
        for i in inputs:
            reverse[i].append(j)
            work.edges += 1
    return reverse, [False] * len(layer)


class Pipeline:
    """Keep one materialization. Index only layers reached by partial edits."""

    def __init__(self):
        self.plan = None
        self.work = Work()

    def apply(self, plan, source):
        w = self.work
        w.plans += 1
        if plan is not self.plan or len(source) != len(self.source):
            self.index = []
            self.rows = [None] * len(plan)
            self.plan = plan
        else:
            changed = []
            w.sources += len(source)
            for i, value in enumerate(source):
                if value != self.source[i]:
                    changed.append(i)
            w.deltas += len(changed)
            if not changed:
                return self.answer
            self.source = source
            self._update(changed)
            return self.answer

        # First job, replacement plan or changed arity.
        self.source = source
        self.answer = _sweep(plan, source, w, self.rows, 0)
        return self.answer

    def _update(self, changed):
        w = self.work
        previous = self.source
        for level, layer in enumerate(self.plan):
            if len(changed) == len(previous):
                self.answer = _sweep(self.plan, previous, w, self.rows, level)
                return
            # A partial update always reaches layers in prefix order.
            if level == len(self.index):
                self.index.append(_index(layer, len(previous), w))
            w.layers += 1
            reverse, marked = self.index[level]
            todo = []
            for i in changed:
                for j in reverse[i]:
                    w.visits += 1
                    if not marked[j]:
                        marked[j] = True
                        todo.append(j)
            row = self.rows[level]
            changed = []
            for j in todo:
                marked[j] = False
                value = _evaluate(layer[j], previous, w)
                w.tests += 1
                if value != row[j]:
                    row[j] = value
                    w.writes += 1
                    changed.append(j)
            w.pushes += len(changed)
            if not changed:
                return
            previous = row
        w.publish += len(previous)
        self.answer = tuple(previous)


def _unary(width, op):
    return tuple((op, (j,)) for j in range(width))


def invoices():
    # 64 line items, 16 orders, then fixed-point adjustments in cents.
    return (
        tuple((lambda x: x[0] * x[1], (2*j, 2*j+1)) for j in range(64)),
        _unary(64, lambda x: (97*x[0] + 50) // 100),
        tuple((sum, tuple(range(i, i+4))) for i in range(0, 64, 4)),
        _unary(16, lambda x: x[0] - (x[0] // 20 if x[0] > 5000 else 0)),
        _unary(16, lambda x: x[0] + (450 if x[0] < 8000 else 0)),
        _unary(16, lambda x: (109*x[0] + 50) // 100),
        _unary(16, lambda x: (131*x[0] + 50) // 100),
        _unary(16, lambda x: ((x[0] + 2) // 5) * 5),
    )


def blur():
    # Repeated five-point smoothing with clamped image boundaries.
    def pixel(x):
        return (4*x[0] + sum(x[1:]) + 4) // 8

    grid = []
    for i in range(144):
        y, x = divmod(i, 12)
        grid.append((pixel, (i, i-1 if x else i, i+1 if x < 11 else i,
                             i-12 if y else i, i+12 if y < 11 else i)))
    return (tuple(grid),) * 14


def schedule():
    # Each operation waits for two previous completions.
    def finish(x):
        return max(x) + 3

    return (tuple((finish, (i, (i+1) % 64)) for i in range(64)),) * 18


def broadcast(spare=False):
    # One common offset, with an optional lane independent of the offset.
    first = tuple((sum, (i+1,) if spare and i == 63 else (0, i+1))
                  for i in range(64))
    return (first,) + (_unary(64, lambda x: x[0] + 1),) * 11


def _rare(plan, values, increment):
    for job in range(81):
        if job and job % 10 == 0:
            i = (job // 10 * 37) % len(values)
            values[i] += increment
        yield plan, tuple(values)


def _stress(plan, dense):
    for job in range(9):
        yield plan, (job,) + tuple(i + (job if dense else 0) for i in range(64))


def _run(name, jobs):
    raw, last, reuse = Work(), Last(), Pipeline()
    saved = []
    for plan, source in jobs:
        expected = direct(plan, source, raw)
        a = last.apply(plan, source)
        b = reuse.apply(plan, source)
        assert a == b == expected
        saved.append((a, b, expected))
    results = (raw, last.work, reuse.work)
    del last, reuse
    assert all(a == b == expected for a, b, expected in saved)
    for method, w in zip(("direct", "last", "reuse"), results):
        print(name, method, *vars(w).values())


def _versions():
    # Same source at each plan transition. Vary input order, code and wiring.
    def subtract(x):
        return x[0] - x[1]

    a = (((subtract, (0, 1)),),)
    b = (((subtract, (1, 0)),),)
    c = (((sum, (1, 0)),),)
    d = (((sum, (1, 1)),),)
    for plan in (a, b, c, d, a):
        yield plan, (9, 2)
        yield plan, (8, 2)
        yield plan, (9, 2)
    yield a, (9, 2, 4)
    yield a, (9, 2, 5)
    yield a, (9, 2)


def main():
    print("case method", *vars(Work()))
    prices = [v for i in range(64) for v in (100 + 13*i, 1 + i % 4)]
    _run("invoice", _rare(invoices(), prices, 1))
    _run("blur", _rare(blur(), [(i*43) % 200 for i in range(144)], 32))
    _run("schedule", _rare(schedule(), [i % 9 for i in range(64)], 7))
    plan = schedule()
    _run("cut", [(plan, (v,) + (10,) * 63) for v in (0, 1)])
    _run("fanout", _stress(broadcast(), False))
    _run("near", _stress(broadcast(spare=True), False))
    _run("dense", _stress(broadcast(), True))
    _run("version", _versions())


if __name__ == "__main__":
    main()
