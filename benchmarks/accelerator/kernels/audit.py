"""Complete output, mutation, bound witnesses and alternate history checks."""
import gc
from engines import Job, reference


class Fault(ValueError):
    """A short, public failure location."""


def require(ok, cause):
    if not ok:
        raise Fault(cause)


def unchanged(current, before):
    if before is None:
        return current is None
    return (type(current) is dict and list(current) == list(before) and current == before
            and all(type(x) is str and type(y) is int for x, y in current.items()))


def verify(result, expected):
    require(len(result) == len(expected), "reply count")
    for i, (row, wanted) in enumerate(zip(result, expected)):
        require(type(row) is tuple and len(row) == len(wanted) and
                all(type(v) is int for v in row) and row == wanted, f"wrong reply {i}")


def invoke(make, job, expected, tick=None):
    """Copy caller inputs outside the clock, then build, apply, release and check."""
    initial = job.initial.copy() if job.initial is not None else None
    frames = tuple((tuple(iter(items)), updates.copy()) for items, updates in job.frames)
    score, post, k, capacity = job.score, job.post, job.k, job.capacity
    if tick is not None:
        gc.collect(0)
        start = tick()
    engine = make(score, post, initial, k, capacity)
    apply = engine.apply
    output = []
    for i, (items, edits) in enumerate(frames):
        output.append(apply(items, edits))
        if i == 0 and tick is not None:
            first = tick()
    del apply, engine
    if tick is not None:
        stop = tick()
        require(start < first <= stop, "timer resolution")
    require(unchanged(initial, job.initial), "changed initial")
    for i, ((items, updates), (old, before)) in enumerate(zip(frames, job.frames)):
        require(items == old and unchanged(updates, before), f"changed input {i}")
    verify(output, expected)
    return [stop-start, first-start] if tick is not None else None


def witnesses(make):
    """A second full map must recover the uncached keys. Logs are outside timed code."""
    ids = tuple((1 << 83)+i for i in range(17))
    for cap in (0, 1, 4):
        for watch in (False, True):
            seen, transformed = set(), set()

            def score(x, *reader):
                seen.add(x)
                amount = reader[0]("increase") if watch else 5
                return 3*x + amount

            def post(raw):
                transformed.add(raw)
                return 7-2*raw

            original = {"increase": 5} if watch else None
            engine = make(score, post, original, None, cap)
            if watch:
                require(original == {"increase": 5}, "initial mutation")
                original["increase"] = -7
            for items in (ids, ids[::-1], ids[5:] + ids[:5]):
                seen.clear()
                transformed.clear()
                wanted = tuple(7-2*(3*x+5) for x in items)
                verify([engine.apply(items, {})], [wanted])
                require(len(set(items)-seen) <= cap, f"source reuse beyond {cap}")
                raw = {3*x+5 for x in items}
                require(len(raw-transformed) <= 2*cap, f"post reuse beyond {cap}")


def probes():
    big = 1 << 139
    keys = (big, -big, 0, 0, -7, 19, -big, 20, 1, 5, 2)
    for state in (None, {}, {"gate": 0, "a": -big, "b": big}):
        def score(item):
            return item + (item % 7)

        def watch(item, read, active=bool(state)):
            if item < 0 or not active:
                return item
            if item == 0:
                return read("a") + read("a")
            return item + read("b" if read("gate") else "a")

        def post(value):
            return 9 if value == 0 else -(value // 6)

        for cap in (0, 1, 3, 12):
            for k in (None, 1, 4):
                frames = []
                for i in range(9):
                    live = keys[i:]+keys[:i]
                    items = live[:4] if i % 3 == 2 else live
                    if k is None and i in (0, 4, 8):
                        items = ()
                    edits = ({}, {"a": 11}, {"gate": 1}, {"a": -211}, {"b": -big},
                             {"a": 15, "gate": 0}, {"gate": 0}, {"a": 11}, {})[i] if state else {}
                    frames.append((items, edits))
                yield Job(f"probe-{len(state) if state is not None else -1}-{cap}-{k}",
                          score if state is None else watch, post, state, k, cap, tuple(frames))
    # A large top reply with every position tied and changing frame length.
    yield Job("ties", lambda x: x, lambda _: -big, None, 257, 1,
              (((3,)*257, {}), ((3,)*300, {}), ((4,)*257, {})))


def ownership(make):
    """The same edit mapping can be reused after a call. Instances are independent."""
    original = {"price": 19, "tax": 3}
    def score(item, read):
        return item+read("price") if item else read("tax")

    def post(value):
        return value*2

    one = make(score, post, original, None, 8)
    two = make(score, post, original, 2, 8)
    original.clear()
    edits = {"price": -5}
    items = (1, 0, 1)
    first = one.apply(items, edits)
    require(unchanged(edits, {"price": -5}), "changed replacement")
    edits.clear()
    edits["tax"] = 4
    ranked = two.apply(items, edits)
    require(unchanged(edits, {"tax": 4}), "changed replacement")
    edits.clear()
    verify([one.apply(items, edits), two.apply(items, edits), first, ranked],
           [(-8, 6, -8), (0, 2), (-8, 6, -8), (0, 2)])


def exercise(make):
    ownership(make)
    witnesses(make)
    for job in probes():
        invoke(make, job, reference(job))
