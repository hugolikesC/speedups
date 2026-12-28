"""Small independent checks using only generated tables and edits."""

from itertools import product
from random import Random
import sys

from analysis import account, describe, _edges


def integers(counts):
    assert type(counts) is dict
    assert all(type(k) is str and type(v) is int and v >= 0 for k, v in counts.items())


def documents(initial, edits):
    docs = [initial]
    for start, stop, data in edits:
        old = docs[-1]
        docs.append(old[:start] + data + old[stop:])
    return docs


def trace(doc, transitions, costs):
    history = [(0, 0)]
    for byte in doc:
        s, total = history[-1]
        history.append((transitions[s][byte], total + costs[s][byte]))
    return history


def edges(a, b):
    p = s = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    while p + s < min(len(a), len(b)) and a[-1 - s] == b[-1 - s]:
        s += 1
    return p, s


def structural(sample):
    initial, t, c, edits = sample
    docs = documents(initial, edits)
    sizes = list(map(len, docs))
    stats = describe(sample)
    integers(stats)
    assert (stats["states"], stats["edits"], stats["replies"]) == (len(t), len(edits), len(docs))
    assert stats["whole_rescan_bytes"] == sum(sizes)
    assert stats["whole_scan_byte_state_upper_bound"] == len(t) * sum(sizes)
    assert (stats["initial_bytes"], stats["final_bytes"]) == (sizes[0], sizes[-1])
    assert stats["empty_documents"] == sizes.count(0)
    assert stats["peak_length"] == max(sizes)
    assert stats["no_op_edits"] == sum(a == b for a, b in zip(docs, docs[1:]))
    assert stats["inserted_bytes"] == sum(len(data) for _, _, data in edits)
    assert stats["removed_bytes"] == sum(j - i for i, j, _ in edits)
    assert stats["shifted_suffix_bytes"] == sum(
        len(doc) - j for doc, (i, j, data) in zip(docs, edits) if len(data) != j - i)
    assert stats["whole_edits"] == sum(i == 0 and j == len(doc)
                                       for doc, (i, j, _) in zip(docs, edits))
    kinds = [(i != j, bool(data)) for i, j, data in edits]
    for name, flags in zip(("empty_edits", "insertions", "deletions", "replacements"),
                           product((False, True), repeat=2)):
        assert stats[name] == kinds.count(flags)

    reach = {0}
    for _ in t:
        reach |= {s for row in reach for s in t[row]}
    resets = {b for b in range(256) if all(t[s][b] == t[0][b] for s in reach)}
    assert (len(reach), len(resets)) == (stats["reachable_states"], stats["reachable_reset_symbols"])
    assert stats["max_abs_reachable_cost"] == max(max(max(c[s]), -min(c[s])) for s in reach)
    prefixes, suffixes, savings = [], [], []
    for old, new in zip(docs, docs[1:]):
        p, s = edges(old, new)
        prefixes.append(p)
        suffixes.append(s)
        saved = s
        if len(reach) > 1:
            for b in new[len(new) - s:]:
                saved -= 1
                if b in resets:
                    break
        savings.append(saved)
        # Verify the proposed join against two whole walks, including score deltas.
        before, after = trace(old, t, c), trace(new, t, c)
        assert before[p] == after[p]
        if saved:
            assert before[-1 - saved][0] == after[-1 - saved][0]
            predicted = after[-1 - saved][1] + before[-1][1] - before[-1 - saved][1]
            assert (before[-1][0], predicted) == after[-1]
    assert stats["suffix_reuse_edits"] == sum(bool(s) for s in savings)
    assert stats["suffix_saved_bytes"] == sum(savings)
    assert stats["common_prefix_bytes"] == sum(prefixes)
    assert stats["common_suffix_bytes"] == sum(suffixes)
    assert stats["changed_old_bytes"] == sum(sizes[:-1]) - sum(prefixes) - sum(suffixes)
    assert stats["changed_new_bytes"] == sum(sizes[1:]) - sum(prefixes) - sum(suffixes)
    prefix_work = sum(sizes) - sum(prefixes)
    assert stats["prefix_replay_bytes"] == prefix_work
    assert stats["core_replay_bytes"] == prefix_work - sum(suffixes)
    assert stats["reset_replay_bytes"] == prefix_work - sum(savings)
    return stats


def geometry():
    words = [bytes(w) for n in range(4) for w in product((0, 255), repeat=n)]
    for a in words:
        for i in range(len(a) + 1):
            for j in range(i, len(a) + 1):
                for data in words:
                    b = a[:i] + data + a[j:]
                    assert _edges(bytearray(a), i, j, data) == edges(a, b)

    # State 2 is unreachable. Byte 4 resets only the reachable states.
    columns = {1: ((1, 0, 2), (0, 0, -(1 << 31))),
               2: ((1, 1, 1), (3, -2, 3)),
               3: ((0, 0, 0), (7, 7, 7)),
               4: ((0, 0, 2), (0, 0, 0)),
               5: ((0, 1, 2), (1, 1, 1))}
    pairs = [columns.get(b, ((0, 1, 2), (0, 0, 0))) for b in range(256)]
    t, c = (tuple(zip(*rows)) for rows in zip(*pairs))
    stats = structural((b"\x01\x02\x04", t, c, [(1, 2, b"\x03\x05"), (0, 4, b""),
                                                 (0, 0, b"\x04\x04")]))
    assert (stats["transition_columns"], stats["joint_columns"]) == (5, 6)
    assert (stats["reset_symbols"], stats["uniform_reset_symbols"]) == (2, 1)
    assert stats["reachable_reset_symbols"] == 3 and stats["permutation_symbols"] == 253
    assert (stats["peak_length"], stats["whole_rescan_bytes"], stats["prefix_replay_bytes"]) == (4, 9, 8)
    for offset in (0, 1, 4095, 4096, 4097, 8210):
        tail = b"z" * offset + b"\x02\x05\x05"
        stats = structural((b"\x01" + tail, t, c, [(0, 1, b"\0")]))
        assert stats["suffix_saved_bytes"] == 2
        assert trace(b"\x01" + tail, t, c)[-1] == (1, 0)
        assert trace(b"\0" + tail, t, c)[-1] == (1, 5)
    stats = structural((b"aaaXYZ", t, c, [(0, 1, b""), (1, 4, b"abY"), (0, 5, b"aabYZ")]))
    assert (stats["whole_rescan_bytes"], stats["prefix_replay_bytes"], stats["core_replay_bytes"]) == (21, 12, 7)
    assert (stats["gap_bytes"], stats["max_gap_bytes"], stats["touching_pairs"]) == (1, 1, 1)
    only_zero = ((0,) * 256, (1,) * 256)
    stats = structural((b"xyz", only_zero, c[:2], [(0, 1, b"X")]))
    assert stats["reset_symbols"] == 0 and stats["suffix_saved_bytes"] == 2


class Opaque:
    __hash__ = None
    __slots__ = ("function",)

    def __init__(self, function):
        self.function = function

    def __call__(self, *args):
        return self.function(*args)


def callbacks(t, c):
    def step(data, state, /):
        score = 0
        for byte in data:
            score += c[state][byte]
            state = t[state][byte]
        return state, score

    def scan(data, /):
        return tuple(step(data, s) for s in range(len(t)))

    def merge(left, right, /):
        return tuple((right[s][0], score + right[s][1]) for s, score in left)

    return Opaque(scan), Opaque(merge), Opaque(step)


class Hybrid:
    """Unweakrefable control using all three interfaces and empty slices."""

    __slots__ = ("doc", "scan", "merge", "step", "head", "answers")

    def __init__(self, doc, scan, merge, step, n, answers):
        self.doc, self.scan, self.merge, self.step = doc, scan, merge, step
        self.answers = answers
        self.head = scan(doc[:1])
        assert len(self.head) == n

    def finish(self, summary, remainder):
        s, subtotal = summary[0]
        end, delta = self.step(remainder, s)
        self.answers.append((end, subtotal + delta))
        return self.answers[-1]

    def value(self):
        return self.finish(self.head, self.doc[1:])

    def replace(self, start, stop, data):
        self.doc = self.doc[:start] + data + self.doc[stop:]
        self.head = self.scan(self.doc[:1])
        combined = self.merge(self.head, self.scan(self.doc[1:2]))
        return self.finish(combined, self.doc[2:])


class CachedStep:
    def __init__(self, doc, scan, merge, step, n):
        self.doc, self.step = doc, step
        self.answer = step(doc, 0)

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        new = self.doc[:start] + data + self.doc[stop:]
        if new != self.doc:
            self.answer = self.step(new, 0)
            self.doc = new
        return self.answer


def accounting(sample):
    initial, t, c, edits = sample
    docs = documents(initial, edits)
    answers = []

    def make(doc, scan, merge, step, n, /):
        assert n == len(t)
        for fn in (scan, merge, step):
            try:
                hash(fn)
            except TypeError:
                continue
            raise AssertionError("wrapper must be unhashable")
        return Hybrid(doc, scan, merge, step, n, answers)

    funcs = callbacks(t, c)
    stats = account(make, sample, *funcs)
    integers(stats)
    assert answers == [trace(doc, t, c)[-1] for doc in docs]
    assert stats["engine_weakref_supported"] == stats["engine_released"] == 0
    assert stats["replies"] == len(answers) and stats["edits"] == len(edits)
    assert stats["no_callback_edits"] == 0 and stats["states"] == len(t)
    a, b = [int(bool(initial))], [max(0, len(initial) - 1)]
    x = [int(len(doc) > i) for doc in docs[1:] for i in (0, 1)]
    y = [max(0, len(doc) - 2) for doc in docs[1:]]
    for prefix, scans, steps, merges in (
            ("make_", a, [], 0), ("value_", [], b, 0), ("setup_", a, b, 0),
            ("edit_", x, y, len(edits)), ("release_", [], [], 0),
            ("", a + x, b + y, len(edits))):
        expected = dict(scan_calls=len(scans), scanned_bytes=sum(scans),
                        step_calls=len(steps), stepped_bytes=sum(steps),
                        merge_calls=merges, merge_rows=len(t) * merges,
                        largest_scan_bytes=max(scans, default=0),
                        largest_step_bytes=max(steps, default=0),
                        empty_scan_calls=scans.count(0), empty_step_calls=steps.count(0),
                        byte_state_upper_bound=len(t) * sum(scans) + sum(steps))
        for key, value in expected.items():
            assert stats[prefix + key] == value, prefix + key
    assert stats["peak_edit_scanned_bytes"] == min(2, max(map(len, docs[1:]), default=0))
    assert stats["peak_edit_stepped_bytes"] == max(y, default=0)
    assert stats["peak_edit_merge_calls"] == int(bool(edits))
    assert stats["peak_edit_byte_state_upper_bound"] == max(
        (min(2, len(d)) * len(t) + max(0, len(d) - 2) for d in docs[1:]), default=0)

    other = account(CachedStep, sample, *funcs)
    assert other["no_callback_edits"] == sum(a == b for a, b in zip(docs, docs[1:]))
    assert other["scanned_bytes"] == other["merge_calls"] == 0
    assert other["stepped_bytes"] == len(initial) + sum(
        len(b) for a, b in zip(docs, docs[1:]) if b != a)
    assert other["engine_weakref_supported"] == 1
    if sys.implementation.name == "cpython":
        assert other["engine_released"] == 1
        assert stats["wrappers_released"] == other["wrappers_released"] == 3
    return stats


def streams():
    parity = tuple(tuple(s ^ (b & 1) for b in range(256)) for s in (0, 1))
    costs = ((1,) * 256, (-2,) * 256)
    edits = [(2, 2, b"c"), (1, 1, b""), (0, 3, b""), (0, 0, b"ba")]
    stats = accounting((b"ab", parity, costs, edits))
    assert (stats["scanned_bytes"], stats["stepped_bytes"], stats["byte_state_upper_bound"]) == (7, 3, 17)
    assert structural((b"ab", parity, costs, edits))["whole_rescan_bytes"] == 10
    for seed in (1, 2):
        rng = Random(seed)
        for n in (1, 2, 7, 16):
            t = tuple(tuple(0 if b % 19 == 0 else rng.randrange(n)
                            for b in range(256)) for _ in range(n))
            c = tuple(tuple(rng.choice((-(1 << 31), (1 << 31) - 1, rng.randrange(-8, 9)))
                            for _ in range(256)) for _ in range(n))
            structural((b"", t, c, []))
            accounting((b"", t, c, []))
            initial = doc = bytes(range(256))
            edits = []
            for _ in range(64):
                i = rng.randrange(len(doc) + 1)
                j = rng.randrange(i, len(doc) + 1)
                data = rng.choice((b"", doc[i:j], b"aaa", rng.randbytes(rng.randrange(20))))
                edits.append((i, j, data))
                doc = doc[:i] + data + doc[j:]
            edits.extend([(0, len(doc), b""), (0, 0, b""), (0, 0, b"\0\xff")])
            sample = (initial, t, c, edits)
            structural(sample)
            accounting(sample)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    geometry()
    streams()
    print("Geometry, reset replay, callback accounting and release checks passed.")
