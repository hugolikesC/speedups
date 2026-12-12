"""Hand counts and an independent online replay of retained full paths."""

from random import Random

from analyzer import analyze


def equal(x, y):
    return type(x) is type(y) and x == y


class Replay:
    """Filter complete traces one observation at a time, then really run misses."""

    def __init__(self, initial, compute, policy):
        self.inputs = list(initial)
        self.compute = compute
        self.policy = policy
        self.paths = {}
        self.calls = self.hits = self.memo_hits = self.peak = 0
        self.reads = self.asks = self.vreads = self.vasks = 0

    def query(self, q):
        if q in self.memo:
            self.memo_hits += 1
            return self.memo[q]
        paths = self.paths.get(q, [])
        pos = 0
        while paths:
            trace, answer = paths[0]
            if len(trace) == pos:
                self.hits += 1
                self.memo[q] = answer
                return answer
            kind, index = trace[pos][0]
            if kind == "input":
                self.vreads += 1
                actual = self.inputs[index]
            else:
                self.vasks += 1
                actual = self.query(index)
            paths = [p for p in paths if equal(p[0][pos][1], actual)]
            pos += 1

        observed = {}

        def read(i):
            self.reads += 1
            observed["input", i] = self.inputs[i]
            return self.inputs[i]

        def ask(child):
            self.asks += 1
            value = self.query(child)
            observed["question", child] = value
            return value

        self.calls += 1
        result = self.compute(q, read, ask)
        self.memo[q] = result
        record = (tuple(observed.items()), result)
        if self.policy == "last":
            self.paths[q] = [record]
            refs = sum(len(items[0][0]) + 1 for items in self.paths.values())
            self.peak = max(self.peak, refs)
        if self.policy == "history":
            self.paths.setdefault(q, []).append(record)
        return result

    def run(self, frames):
        replies = []
        for edits, requests in frames:
            for slot, value in edits.items():
                self.inputs[slot] = value
            self.memo = {}
            replies.append(tuple(self.query(q) for q in requests))
        return replies

    def verify(self, result):
        name = self.policy + "_"
        counts = (self.calls, self.hits, self.memo_hits, self.reads, self.asks,
                  self.vreads, self.vasks)
        keys = ("calls", "hits", "memo_hits", "compute_reads", "compute_asks",
                "verify_reads", "verify_asks")
        assert tuple(result[name + k] for k in keys) == counts
        if self.policy == "direct":
            return
        records = [(q, path) for q, paths in self.paths.items() for path, _ in paths]
        prefixes = set()
        for q, path in records:
            typed = tuple((op, type(x), x) for op, x in path)
            prefixes.update((q, typed[:i]) for i in range(1, len(path) + 1))
        assert result[name + "traces"] == len(records)
        assert result[name + "refs"] == len(records) + len(prefixes)
        if self.policy == "last":
            assert result["last_peak_refs"] == self.peak
        else:
            assert result["history_edges"] == len(prefixes)
            assert result["history_unshared_refs"] == sum(1 + len(p) for _, p in records)


def compare(sample, expected=None):
    initial, _, compute, frames = sample
    snapshot = [(dict(edits), queries) for edits, queries in frames]
    direct = Replay(initial, compute, "direct")
    replies = direct.run(frames)
    if expected is None:
        expected = replies
    stats = analyze(sample, expected=expected)
    assert stats["complete"] == 1
    assert all(type(key) is str and type(value) is int and value >= 0
               for key, value in stats.items())
    assert stats["requests"] == sum(map(len, replies))
    direct.verify(stats)
    for name in ("last", "history"):
        model = Replay(initial, compute, name)
        replay = model.run(frames)
        for a, b in zip(replay, replies):
            assert len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
        model.verify(stats)
    assert frames == snapshot
    return stats


def hand_counts():
    def alternate(q, read, ask):
        return read(1) if read(0) else None

    xs = ["x", b"x"] * 3
    sample = ((1, None), 1, alternate, [({1: x}, (0, 0)) for x in xs])
    expected = [(x, x) for x in xs]
    a = compare(sample, expected)
    assert (a["direct_calls"], a["last_calls"], a["history_calls"]) == (6, 6, 2)
    assert a["history_edges"] == 3 and a["history_payload_charge"] == 10
    assert a["last_verify_reads"] == a["history_verify_reads"] == 10
    assert a["history_compute_reads"] == 4

    for limits, reason in (({"max_refs": 3}, "ref_skips"),
                           ({"max_payload": 8}, "payload_skips")):
        b = analyze(sample, expected, **limits)
        assert b["complete"] == 0 and b[reason] == 3
        assert b["last_calls"] == 6 and b["history_calls"] == 4
        assert b["last_refs"] == 0 and b["history_refs"] == 3
        assert b["last_verify_reads"] == 6 and b["history_verify_reads"] == 10
    assert analyze(sample, expected, max_refs=5, max_payload=10) == a
    b = analyze(sample, expected, max_refs=0)
    assert b["ref_skips"] == 6 and b["history_calls"] == 6 and b["requests"] == 12

    def nested(q, read, ask):
        if q == 0:
            return read(0) % 2
        if q == 1:
            return read(1 + ask(0)) + ask(0)
        return 2 * ask(1)

    states = [(0, 10, 9), (2, 10, 8), (1, 11, 9), (3, 12, 9), (0, 10, 8), (0, 11, 8)]
    sample = (states[0], 3, nested, [(dict(enumerate(v)), (2, 1, 2, 0)) for v in states])
    expected = [(20, 10, 20, 0)] * 2 + [(20, 10, 20, 1)] * 2
    expected += [(20, 10, 20, 0), (22, 11, 22, 0)]
    b = compare(sample, expected)
    assert (b["direct_calls"], b["last_calls"], b["history_calls"]) == (18, 11, 9)
    assert (b["last_verify_reads"], b["history_verify_reads"]) == (8, 9)
    assert (b["last_verify_asks"], b["history_verify_asks"]) == (10, 10)
    assert (b["history_traces"], b["history_edges"], b["history_extra_hits"]) == (9, 11, 2)


def edge_cases():
    class Constant:
        __hash__ = None

        def __call__(self, q, read, ask):
            return (None, 1, "1", b"1")[q]

    compare(((), 0, Constant(), []))
    compare(((), 0, Constant(), [({}, ())]))
    data = ((), 4, Constant(), [({}, ()), ({}, (0, 1, 3, 2, 1)), ({}, (1, 0))])
    c = compare(data)
    assert c["history_refs"] == c["history_calls"] == 4 and c["observations"] == 0
    wrong = [[], [(), (None, 1, "1", b"1", 1), (1, None)],
             [(), (None, True, b"1", "1", 1), (1, None)],
             [(), (None, 1, b"1", "1", 1), (1,)], [(), [], ()]]
    for expected in wrong:
        try:
            analyze(data, expected)
        except ValueError:
            pass
        else:
            raise AssertionError("mismatched expected replies were accepted")

    def guarded(q, read, ask):
        if q == 1501:
            return ask(1500) if ask(1500) else ask(1499)
        if q == 1500:
            return read(0)
        return ask(q - 1) + 1 if q and read(1) else 0

    # An old branch would exceed the live depth bound on the third frame.
    frames = [({}, (1501,)), ({1: 1}, ()), ({0: 1}, (1501, 23)), ({1: 0, 0: 0}, (1501,))]
    compare(((0, 0), 1502, guarded, frames), [(0,), (), (1, 23), (0,)])


def cycles():
    # Every chain has five distinct states and no consecutive equal states.
    def chain(q, read, ask):
        if q < 12:
            return read(q)
        return ask(q - 12) + ask(q - 12) + 1

    frames = []
    expected = []
    roots = tuple(range(36, 48)) + (47, 36)
    for step in range(200):
        edits = {i: (step + i) % 5 for i in range(12)}
        frames.append((edits, roots))
        expected.append(tuple(8 * edits[q % 12] + 7 for q in roots))
    sample = ((0,) * 12, 48, chain, frames)
    stats = analyze(sample, expected)
    assert stats["complete"] and stats["direct_calls"] == stats["last_calls"] == 9600
    assert stats["history_calls"] == 240 and stats["history_refs"] == 480
    assert stats["last_refs"] == 96 and stats["history_verify_asks"] == 199 * 36
    assert stats["history_verify_reads"] == 199 * 12

    # Changing just the final observation defeats both kinds of reuse.
    def wide(q, read, ask):
        return sum(read(i) for i in range(32))

    frames = [({31: v}, (0,)) for v in range(200)]
    sample = ((0,) * 32, 1, wide, frames)
    stats = analyze(sample, [(v,) for v in range(200)])
    assert stats["direct_calls"] == stats["last_calls"] == stats["history_calls"] == 200
    assert stats["history_verify_reads"] == stats["last_verify_reads"] == 199 * 32
    assert stats["history_refs"] == 431 and stats["history_unshared_refs"] == 6600


def number(x):
    if type(x) is int:
        return x
    if type(x) is str:
        return 11 + sum(map(ord, x))
    if type(x) is bytes:
        return 13 + sum(x)
    return 17


def generated(seed):
    def mixed(q, read, ask):
        if q < 5:
            return read(q)
        base = q // 5 * 5 - 5
        k = number(read(q % 9))
        child = base + (q + k) % 5
        x = number(ask(child))
        if (k + x) % 4 == 1:
            return ask(child)
        if x % 2:
            return read((number(read(q % 9)) + x) % 9)
        y = number(ask(base + (x + q) % 5))
        return (x + y) % 5

    rng = Random(seed)
    pool = (None, 0, 1, -10**18, 10**18, "", b"", "x", b"x", "\udffe", b"\xff")
    initial = tuple(rng.choice(pool) for _ in range(9))
    frames = []
    for _ in range(35):
        edits = {i: rng.choice(pool) for i in rng.sample(range(9), rng.randrange(6))}
        queries = tuple(rng.choices(range(30), k=rng.randrange(12)))
        frames.append((edits, queries))
    return initial, 30, mixed, frames


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    hand_counts()
    edge_cases()
    cycles()
    for seed in range(8):
        compare(generated(seed))
    print("Hand counts, caps, ordered replies and independent online replays passed.")
