"""Small hand controls and independent lazy validation using raw input sets."""

from collections import Counter
from random import Random

from analysis import describe


def mixed(i):
    page, offset = divmod(i, 1024)
    return offset ^ ((633 * page) % 1024)


def same_reply(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


class Lazy:
    """Store true indices and compare last write times only when asked."""

    def __init__(self, compute, project):
        self.compute = compute
        self.project = project
        self.entries = {}
        self.writes = {}
        self.counts = Counter()

    def valid(self, q):
        _, deps, stamp = self.entries[q]
        return all(self.writes.get(self.project(i), -1) <= stamp for i in deps)

    def query(self, q, nested=False):
        if q in self.entries and (self.project is None or self.valid(q)):
            self.counts["nested_hits" if nested else "root_hits"] += 1
            return self.entries[q]

        deps = set()

        def read(i):
            self.counts["reads"] += 1
            deps.add(i)
            return self.inputs[i]

        def ask(p):
            self.counts["asks"] += 1
            value, child, _ = self.query(p, True)
            deps.update(child)
            return value

        self.counts["calls"] += 1
        value = self.compute(q, read, ask)
        entry = self.entries[q] = (value, deps, self.now)
        self.ran[q] = nested
        if self.project is not None:
            self.counts["read_bits"] += len(set(map(self.project, deps)))
        return entry

    def frame(self, now, slots, changed, roots):
        self.now, self.inputs, self.ran = now, slots, {}
        if self.project is None:
            self.entries.clear()
        elif changed:
            # Observe validity transitions for accounting without evicting.
            live = [q for q in self.entries if self.valid(q)]
            bits = set(map(self.project, changed))
            self.counts["change_bits"] += len(bits)
            for bit in bits:
                self.writes[bit] = now
            for q in live:
                if not self.valid(q):
                    self.counts["invalidations"] += 1
                    if self.entries[q][1].isdisjoint(changed):
                        self.counts["collision_invalidations"] += 1
        return tuple(self.query(q)[0] for q in roots)


def compare(sample, expected=None):
    initial, n, compute, frames = sample
    slots = list(initial)
    models = {"direct": Lazy(compute, None), "exact": Lazy(compute, lambda i: i),
              "modulo": Lazy(compute, lambda i: i % 1024), "mixed": Lazy(compute, mixed)}
    ref = Counter(inputs=len(initial), questions=n, frames=len(frames))
    for now, (updates, roots) in enumerate(frames):
        changed = {i for i, v in updates.items() if type(v) is not type(slots[i]) or v != slots[i]}
        for i, v in updates.items():
            slots[i] = v
        ref["edit_slots"] += len(updates)
        ref["effective_edits"] += len(changed)
        ref["effective_frames"] += int(bool(changed))
        ref["empty_effective_frames"] += int(bool(changed) and not roots)
        ref["empty_frames"] += int(not roots)
        ref["requests"] += len(roots)
        ref["checked_positions"] += 3 * len(roots)
        replies = {k: v.frame(now, slots, changed, roots) for k, v in models.items()}
        if expected is not None:
            same_reply(replies["direct"], expected[now])
        for data in replies.values():
            same_reply(data, replies["direct"])

        extras = []
        for name in ("modulo", "mixed"):
            model = models[name]
            diff = model.ran.keys() - models["exact"].ran.keys()
            extras.append(diff)
            ref[name + "_extra_calls"] += len(diff)
            ref[name + "_extra_nested"] += sum(model.ran[q] for q in diff)
            for q in models["exact"].ran:
                deps = models["exact"].entries[q][1]
                ref[name + "_dependency_merges"] += len(deps) - len(set(map(model.project, deps)))
        ref["shared_extra_calls"] += len(extras[0] & extras[1])

    for name, model in models.items():
        for k, v in model.counts.items():
            ref[name + "_" + k] = v

    saved = [(dict(e), r) for e, r in frames]
    actual = describe(sample)
    assert type(actual) is dict and all(type(k) is str and type(v) is int and v >= 0
                                        for k, v in actual.items())
    assert frames == saved
    assert Counter(actual) == ref, {k: (actual.get(k), ref[k]) for k in actual.keys() | ref.keys()
                                    if actual.get(k, 0) != ref[k]}
    for name in models:
        lookups = actual["requests"] + actual[name + "_asks"]
        hits = actual[name + "_root_hits"] + actual[name + "_nested_hits"]
        assert actual[name + "_calls"] + hits == lookups
    for name in ("modulo", "mixed"):
        excess = actual[name + "_calls"] - actual["exact_calls"]
        assert excess == actual[name + "_extra_calls"] <= actual[name + "_collision_invalidations"]
    return actual


def selective():
    def chain(q, read, ask):
        if q == 0:
            return read(0)
        if q == 1:
            return ask(0) + ask(0)
        return ask(1)

    # The first nested call to 0 hits. Its input must still reach question 2.
    roots = (2, 2)
    frames = [({}, (0,)), ({}, roots), ({1024: 1}, roots), ({1657: 1}, roots),
              ({1024: 2}, ()), ({2: 1}, roots), ({0: 5}, roots)]
    initial = (0,) * 1658
    s = compare((initial, 3, chain, frames), [(0,), (0, 0), (0, 0), (0, 0), (), (0, 0), (10, 10)])
    assert (s["direct_calls"], s["exact_calls"], s["modulo_calls"], s["mixed_calls"]) == (16, 6, 12, 9)
    assert s["modulo_extra_nested"] == 4 and s["mixed_extra_nested"] == 2
    assert s["shared_extra_calls"] == 0

    # An actual write before demand supersedes two earlier false invalidations.
    frames = [({}, (1,)), ({1024: 1, 1657: 1}, ()), ({0: 5}, ()), ({}, (1,)),
              ({1024: 2, 1657: 2}, (1, 1)), ({1024: 3}, ())]
    s = compare((initial, 2, chain, frames), [(0,), (), (), (10,), (10, 10), ()])
    assert s["modulo_collision_invalidations"] == 6 and s["mixed_collision_invalidations"] == 4
    assert s["modulo_extra_calls"] == s["mixed_extra_calls"] == s["shared_extra_calls"] == 2

    def union(q, read, ask):
        return read((0, 1024, 1657)[q]) if q < 3 else ask(0) + ask(1) + ask(2)

    frames = [({}, (3,)), ({0: 1, 1024: 1, 1657: 1}, (3, 3))]
    s = compare((initial, 4, union, frames), [(0,), (3, 3)])
    assert s["exact_change_bits"] == 3 and s["exact_read_bits"] == 12
    for name in ("mixed", "modulo"):
        assert s[name + "_change_bits"] == s[name + "_dependency_merges"] == 2
        assert s[name + "_read_bits"] == 10 and s[name + "_extra_calls"] == 0


def opposed():
    def aligned(q, read, ask):
        return read(1024 * q)

    def offset(q, read, ask):
        return read(1024 * q + (633 * q) % 1024)

    requests = tuple(range(16))
    frames = [({}, requests), ({0: 1}, requests)]
    for compute, mod, mix in ((aligned, 32, 17), (offset, 17, 32)):
        result = compare(((0,) * 16384, 16, compute, frames))
        assert result["direct_calls"] == 32 and result["exact_calls"] == 17
        assert (result["modulo_calls"], result["mixed_calls"]) == (mod, mix)


def branches():
    class Gate:
        __hash__ = None

        def __call__(self, q, read, ask):
            if q < 2:
                return read(q)
            return ask(read(2)) if q == 2 else ask(2)

    compare(((), 0, Gate(), []))
    compare(((), 0, Gate(), [({}, ()), ({}, ())]))
    compare(((), 1, lambda q, r, a: None, [({}, (0, 0)), ({}, (0,))]))
    roots = (3, 3)
    frames = [({}, (0, 1)), ({}, roots), ({2: 1}, roots), ({0: b"X"}, roots),
              ({1: "X"}, roots), ({1: b"X"}, ()), ({3: 1}, roots), ({1: b"X"}, roots),
              ({2: 0}, roots), ({1: None}, roots), ({0: None}, roots)]
    expected = [("X", "X")] * 5 + [()] + [(b"X", b"X")] * 4 + [(None, None)]
    s = compare((("X", "X", 0, 0), 4, Gate(), frames), expected)
    assert s["effective_edits"] == 7 and s["direct_calls"] == 29
    assert s["exact_calls"] == s["modulo_calls"] == s["mixed_calls"] == 15

    def boundary(q, read, ask):
        if q == 0:
            return None
        if q == 1:
            return read(1023) + read(1023)
        return ask(1) if ask(0) is None else read(0)

    # A write followed by a reversal still invalidates the old proof.
    both = (2, 0, 2)
    frames = [({1023: 8}, ()), ({}, both), ({1023: 9}, ()), ({1023: 8}, ()),
              ({}, both), ({1023: 8}, (1,))]
    replies = [(), (16, None, 16), (), (), (16, None, 16), (16,)]
    s = compare(((0,) * 1024, 3, boundary, frames), replies)
    assert s["exact_calls"] == s["modulo_calls"] == s["mixed_calls"] == 5
    assert s["exact_reads"] == 4 and s["exact_invalidations"] == 2

    def dormant(q, read, ask):
        return ask(q - 1) + 1 if q and read(0) else 0

    frames = [({0: 0}, (1499,)), ({0: 1}, ()), ({}, (23,)), ({0: 0}, (1499,))]
    compare(((1,), 1500, dormant, frames), [(0,), (), (23,), (0,)])


def number(value):
    if type(value) is int:
        return value
    if type(value) is str:
        return 11 + sum(map(ord, value))
    if type(value) is bytes:
        return 19 + sum(value)
    return 23


def generated(seed):
    rng = Random(seed)
    ids = [page * 1024 + ((lane ^ (633 * page)) % 1024 if page % 2 else lane)
           for page in range(8) for lane in range(8)]
    atoms = (None, 0, 1, -(10**18), 10**18, "a", b"a", "", b"", "雪", b"\xff")
    slots = [None] * 8192
    for i in ids:
        slots[i] = rng.choice(atoms)

    def route(q, read, ask):
        if q < 8:
            return read(q)
        gate = number(read(ids[q]))
        base = 8 * (q // 8 - 1)
        child = base + (q + gate) % 8
        x = number(ask(child))
        if (x + gate) % 3 == 0:
            return ask(child)
        if x % 2:
            return read(ids[(q + x) % len(ids)])
        return (gate + number(ask(base + x % 8))) % 31

    frames = []
    for _ in range(40):
        edits = {i: rng.choice(atoms) for i in rng.sample(ids, rng.randrange(9))}
        frames.append((edits, tuple(rng.choices(range(40), k=rng.randrange(18)))))
    return tuple(slots), 40, route, frames


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable checks")
    selective()
    opposed()
    branches()
    for seed in (1, 2):
        compare(generated(seed))
    print("Wide mask counts, typed replies and lazy timestamp comparisons passed.")
