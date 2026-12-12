"""Standalone verification of the fixtures, oracle and expected failure modes."""

import audit


def require(ok, description):
    if not ok:
        raise AssertionError(description)


def legal(x):
    return (x is None or type(x) in (str, bytes)
            or (type(x) is int and -10**18 <= x <= 10**18))


def same(xs, ys):
    return len(xs) == len(ys) and all(type(x) is type(y) and x == y for x, y in zip(xs, ys))


class Direct:
    """No memo. Check every read and ask on the actual execution path."""

    def __init__(self, initial, count, compute):
        require(type(initial) is tuple and all(map(legal, initial)), "invalid inputs")
        require(type(count) is int and count >= 0 and callable(compute), "invalid question set")
        self.inputs = dict(enumerate(initial))
        self.count = count
        self.compute = compute
        self.stack = []
        self.reads, self.edges = set(), set()
        self.depth = self.calls = self.distinct = 0

    def read(self, i):
        require(type(i) is int and i in self.inputs, "invalid read")
        self.reads.add((self.stack[-1], i))
        return self.inputs[i]

    def ask(self, q):
        limit = self.stack[-1] if self.stack else self.count
        require(type(q) is int and 0 <= q < limit, "invalid ask")
        if self.stack:
            self.edges.add((self.stack[-1], q))
        self.stack.append(q)
        self.depth = max(self.depth, len(self.stack))
        require(self.depth <= 24, "excessive live depth")
        self.calls += 1
        self.reached.add(q)
        answer = self.compute(q, self.read, self.ask)
        require(legal(answer), "invalid answer")
        self.stack.pop()
        return answer

    def apply(self, edits, requests):
        require(type(edits) is dict and type(requests) is tuple, "frame containers")
        for i, value in edits.items():
            require(type(i) is int and i in self.inputs and legal(value), "invalid edit")
        self.inputs.update(edits)
        self.reached = set()
        out = tuple(self.ask(q) for q in requests)
        self.distinct += len(self.reached)
        return out


_ANCHORS = {
    "empty": [(), ()],
    "no-questions": [(), ()],
    "constants": [(), (10**18, None, -1, b"", "", None), (b"",)],
    "example": [(4,), (), (8, 12, 8), (12,)],
    "switch": [(22,), (22,), (77, 7, 7, 77), (), (0, 44, 7), (6, 66, 6)],
    "kind": [(51,), (51,), (71,), (7, 71), (91,)],
    "join": [(), (14, 3), (1, 16, 5), (9,), (8, 19), (3, 14, 1, 4, 14)],
    "ladder": [(23,)] * 48 + [(7, 7, 7), (30, 7, 30)],
}


def bit_answers(state):
    gate, x, y = state
    child = (x, y)[gate]
    return x, y, child, 2 * child + (x, y)[child]


def check_tour(frames, outputs, direct):
    require(frames[0] == ({}, (3,)) and outputs[0] == (0,), "tour start")
    index = 1
    first = []
    for mode in range(3):
        state = (0, 0, 0)
        seen, path = set(), []
        changes = [0, 0, 0, 0]
        flips = equal = selected = 0
        for _ in range(216):
            edits, requests = frames[index]
            require(list(edits) == sorted(edits, reverse=mode == 2), "write order")
            require(all(v in (0, 1) for v in edits.values()), "non-bit write")
            label = tuple(edits.get(i, -1) for i in range(3))
            seen.add((state, label))
            path.append((state, label))
            new = tuple(edits.get(i, state[i]) for i in range(3))
            changes[sum(a != b for a, b in zip(state, new))] += 1
            switched = state[0] != new[0]
            old_child, child = bit_answers(state)[2], bit_answers(new)[2]
            flips += switched
            equal += switched and old_child == child
            selected += old_child != child
            if mode == 1:
                require(requests == () and outputs[index] == (), "missing silent call")
                index += 1
                blank, requests = frames[index]
                require(not blank, "edits before delayed observation")
            require(requests == ((3, 1-new[0], 3) if mode == 2 else (3,)), "demand schedule")
            answers = bit_answers(new)
            require(outputs[index] == tuple(answers[q] for q in requests), "tour answer")
            index += 1
            state = new
        require(len(seen) == 216 and state == (0, 0, 0), "incomplete or open circuit")
        require(changes == [64, 96, 48, 8], "edit distribution")
        require((flips, equal, selected) == (72, 36, 84), "branch coverage")
        if mode == 0:
            first = path
        else:
            require(path == first, "different transitions between schedules")
    require(outputs[index:index+3] == [(0,), (3,), (0,)], "switch tail")
    gap = frames[index+3:-1]
    require(len(gap) == 128 and all(len(e) == 1 and not r for e, r in gap), "silent gap")
    state = [0, 0, 1]
    for edits, _ in gap:
        i, value = next(iter(edits.items()))
        require(state[i] != value, "ineffective silent edit")
        state[i] = value
    require(state == [0, 1, 0] and all(1 not in e for e, _ in gap[1:]), "early edit lost")
    require(outputs[-1] == (2, 1, 1, 0, 2), "lost silent edits")
    require((direct.calls, direct.distinct) == (3700, 2393), "tour call inventory")


def check_cases():
    past = []
    audit._interleave(Direct, past)
    expected = [(31515, 1515, 5, 1515), (2, 31212, 1, 2), (1, 5, 31515),
                (4242,), (34242, 4, 2), (81515, 1, 81515), (81515, 1, 5), (),
                (74040, 4, 0), (3, 3636, 3636, 6), (83636, 3, 6),
                (2, 1, 31212, 1212, 31212), (1, 2, 1, 12, 1), (2, 2), (83636,), (74040,)]
    require([entry[2] for entry in past] == expected, "interleaved answers")
    total, requested = len(past), sum(map(len, expected))
    names = set()
    for name, initial, count, compute, frames in audit._cases():
        require(name not in names and type(frames) is list and frames, "case inventory")
        names.add(name)
        direct = Direct(initial, count, compute)
        values, outputs = list(initial), []
        for index, (edits, requests) in enumerate(frames):
            actual = direct.apply(edits, requests)
            outputs.append(actual)
            # Independently evaluate these synthetic programs in increasing order.
            for i, value in edits.items():
                values[i] = value
            answers = []
            for q in range(count):
                answers.append(compute(q, values.__getitem__, answers.__getitem__))
            require(same(actual, tuple(answers[q] for q in requests)), f"{name} frame {index}")
        if name in _ANCHORS:
            want = _ANCHORS[name]
            require(len(outputs) == len(want) and all(map(same, outputs, want)), name)
        if name == "tour":
            check_tour(frames, outputs, direct)
        elif name == "kind":
            require((1, 0) in direct.reads & direct.edges, "missing dependency type switch")
        elif name == "ladder":
            require(direct.depth == 24, "missing exact depth boundary")
            require(direct.edges == {(q, q - 1) for q in range(1, 1105)}, "historical chain")
            require([r for _, r in frames[:48]] == [(23*k,) for k in range(48, 0, -1)],
                    "wrong block order")
        elif name == "types":
            require(same(outputs[20], ("str", "x", "str", b"x", "changed")), "typed branch")
            require(same(outputs[-3], outputs[-2]), "equal reallocated inputs")
        elif name == "wide":
            sweep = frames[-1][1]
            require(len(sweep) == 200 and len(set(sweep)) == 193, "wide request inventory")
        elif name.startswith("random-"):
            require(len(frames) == 73 and sum(len(d) for d, _ in frames) == 333, name)
            require(direct.depth == 5 and frames[-1][1] == tuple(range(39, -1, -1)), name)
            require(any(sum(p == q for p, _ in direct.reads) > 3 for q in range(count)),
                    "no changing read positions")
        total += len(frames)
        requested += sum(map(len, outputs))
    require((len(names), total, requested) == (13, 1284, 2308), "suite inventory")
    return total


def broken(hook):
    class Broken:
        def __init__(self, *args):
            self.engine = audit.reference(*args)

        def apply(self, edits, requests):
            return hook(self.engine, edits, requests)

    return Broken


def late_read(engine, edits, requests):
    if hasattr(engine, "old"):
        engine.apply(engine.old, ())
    engine.old = edits
    return engine.apply(edits, requests)


def mutate(engine, edits, requests):
    result = engine.apply(edits, requests)
    edits.clear()
    return result


def late_mutation(engine, edits, requests):
    if hasattr(engine, "old"):
        engine.old.clear()
    engine.old = edits
    return engine.apply(edits, requests)


def reorder(engine, edits, requests):
    result = engine.apply(edits, requests)
    if len(edits) > 1:
        first = next(iter(edits))
        edits[first] = edits.pop(first)
    return result


def rollback(engine, edits, requests):
    previous = engine.values.copy()
    result = engine.apply(edits, requests)
    if hasattr(engine, "old") and same(engine.old, result):
        engine.values = previous
    engine.old = result
    return result


def last_silent_only(engine, edits, requests):
    if not requests:
        engine.pending = edits.copy()
        return ()
    changes = getattr(engine, "pending", {})
    changes.update(edits)
    engine.pending = {}
    return engine.apply(changes, requests)


class TooShallow(audit._Replay):
    depth = 0

    def ask(self, q):
        if self.depth == 23:
            raise RecursionError("insufficient supported depth")
        self.depth += 1
        result = super().ask(q)
        self.depth -= 1
        return result


def faults():
    shared = []

    def reset_shared(*args):
        if not shared:
            shared.append(audit.reference(*args))
        else:
            shared[0].__init__(*args)
        return shared[0]

    def hash_key(initial, count, compute):
        hash(compute)
        return audit.reference(initial, count, compute)

    def collapse(initial, count, compute):
        def wrong(q, read, ask):
            return compute(q, lambda i: ask(i) if i < q else read(i), ask)
        return audit.reference(initial, count, wrong)

    def wrong_bool(e, d, r):
        return tuple(True if type(x) is int and x == 1 else x for x in e.apply(d, r))

    yield hash_key, "left factory raised TypeError"
    yield reset_shared, "left frame 1 slot 1"
    yield collapse, "left frame 0 slot 0"
    yield broken(late_read), "left frame 1 slot 0"
    yield broken(mutate), "left frame 0 caller's edits changed"
    yield broken(late_mutation), "reused left caller's edits changed"
    yield broken(reorder), "right frame 3 caller's edits changed"
    yield broken(lambda e, d, r: list(e.apply(d, r))), "left frame 0 expected plain tuple"
    yield broken(lambda e, d, r: e.apply(d, sorted(r))), "left frame 0 slot 0"
    yield broken(lambda e, d, r: e.apply(d, dict.fromkeys(r))), "left frame 0 expected 4 answers"
    yield broken(wrong_bool), "right frame 0 slot 2 expected int 1, got bool True"
    yield broken(lambda e, d, r: e.apply(d, r) if r else ()), "right frame 4 slot 0"
    yield broken(lambda e, d, r: e.apply(dict(list(d.items())[:1]), r)), "right frame 4 slot 0"
    yield broken(rollback), "switch frame 2 slot 0"
    yield broken(lambda e, d, r: tuple(x.decode() if type(x) is bytes else x
                                      for x in e.apply(d, r))), "constants frame 1 slot 3"
    yield broken(lambda e, d, r: e.apply({i: v for i, v in d.items() if v is not None}, r)), (
        "types frame 21 slot 0"
    )
    yield broken(lambda e, d, r: e.apply(d, (q & 255 for q in r))), "wide frame 0 slot 0"
    yield broken(lambda e, d, r: e.apply(d, r[:128])), "wide frame 5 expected 200 answers"
    yield TooShallow, "ladder frame 0 apply raised RecursionError"
    yield broken(last_silent_only), "tour frame 996 slot 0"


def main():
    total = check_cases()
    runs = []

    def observed(*args):
        engine = Direct(*args)
        runs.append(engine)
        return engine

    for make in (observed, audit.reference):
        require(audit.exercise(make) == total, "wrong number of checked calls")
    counts = (len(runs), sum(e.calls for e in runs), sum(e.distinct for e in runs))
    require(counts == (17, 14154, 7173), "unexpected reference work")
    rejected = 0
    for make, diagnostic in faults():
        try:
            audit.exercise(make)
        except AssertionError as exc:
            require(str(exc).startswith(diagnostic), f"wanted {diagnostic!r}, got {exc!r}")
            rejected += 1
        else:
            raise AssertionError(f"missed defect, wanted {diagnostic}")
    require(rejected == 20, "fault count")
    held = []

    def retain(*args):
        held.append(args[2])
        return audit.reference(*args)

    require(audit.release_probe(retain) is False, "missed held callback")
    held.clear()
    print(f"OK | {total} frames | 2308 answers | 2 correct replays | {rejected} faults detected")


if __name__ == "__main__":
    main()
