"""Bounded adversarial checks for the released ranking and snapshot reducers."""

import argparse
from collections import Counter
import gc
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random
import sys
from types import ModuleType
from weakref import ref


def load(root, name):
    source = (root / "speedups" / (name + ".py")).read_bytes()
    key = "_audit_" + name
    module = ModuleType(key)
    sys.modules[key] = module
    exec(compile(source, name + ".py", "exec"), module.__dict__)
    return module, sha256(source).hexdigest()


def need(condition, label):
    if not condition:
        raise AssertionError(label)


def reject(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError("expected " + error.__name__)


class Interrupted(BaseException):
    pass


def ordered(scores):
    # Each bucket is already in ascending ID order.
    buckets = {}
    for i, score in enumerate(scores):
        buckets.setdefault(score, []).append(i)
    return tuple(i for v in sorted(buckets, reverse=True) for i in buckets[v])


def ranking_state(r, scores, k, answer):
    order = ordered(scores)
    need(type(answer) is tuple and all(type(i) is int for i in answer)
         and answer == order[:k], "rank or tie")
    need(list(scores) == r._scores, "stored scores")
    m = min(len(scores), max(32, 2 * k))
    ids = r._front
    need(k <= len(ids) <= min(2 * m, len(scores)), "reserve bound")
    if r._floor is None:
        need(r._edge is None, "empty cutoff")
        relevant = order
    else:
        threshold = r._floor, -r._edge
        relevant = tuple(i for i in order if (scores[i], -i) >= threshold)
    need(tuple(ids) == relevant, "reserve membership")
    keys = r._keys
    if keys is not None:
        need(set(keys) == set(ids), "stale key")
        need(all(keys[a] < keys[b] for a, b in zip(ids, ids[1:])), "key order")
    return order[:k]


def rank_audit(TopK):
    counts = Counter()
    # Five positions put every one-item edit strictly below the bulk threshold.
    moves = tuple(product(range(5), range(2)))
    for initial, k in product(product(range(2), repeat=5), range(1, 6)):
        for a, b in product(moves, repeat=2):
            r = TopK(initial, k)
            prior = r.apply(())
            scores = list(initial)
            first = r.apply((a,))
            scores[a[0]] = a[1]
            expected = ordered(scores)[:k]
            scores[b[0]] = b[1]
            ranking_state(r, scores, k, r.apply((b,)))
            need(first == expected and prior == ordered(initial)[:k], "early ranks changed")
            counts["two_edit_histories"] += 1

    huge = 1 << 65537
    tall = 1 << 4093
    values = (0, 1, 0, -1, 2, tall - 1, tall, -tall, -tall + 1)
    rng = Random(33071)
    saved = []
    for n, k in ((33, 16), (65, 1), (95, 41), (128, 128), (255, 8),
                 (256, 1), (257, 7), (511, 17), (512, 32), (1024, 3), (1025, 31)):
        scores = [rng.choice(values) for _ in range(n)]
        initial = tuple(scores)
        r = TopK(initial, k)
        other = TopK(initial, k)
        quarter = (n + 3) // 4
        for j, size in enumerate((2, 0, 1, 7, 8, 9, 12, quarter - 1,
                                  quarter, quarter + 1, n, 1, 1, 0) * 3):
            batch = tuple((i, scores[i] if p % 5 == 4 else rng.choice(values))
                          for p, i in enumerate(rng.sample(range(n), size)))
            for i, value in batch:
                scores[i] = value
            answer = r.apply(batch)
            expected = ranking_state(r, scores, k, answer)
            need(r.apply(()) == r.apply(batch[::-1]) == expected, "idempotent replacement")
            if batch:
                reject(ValueError, r.apply, batch + (batch[0],))
                reject(TypeError, r.apply, batch + ((0, True),))
                ranking_state(r, scores, k, r.apply(()))
            if j % 5 == 0:
                saved.append((answer, expected))
            counts["mixed_batches"] += 1
        need(other.apply(()) == ordered(initial)[:k], "cross-instance state")
        del r, other
    need(all(answer == expected for answer, expected in saved), "saved ranks")
    counts["saved_ranks"] = len(saved)

    scores = [0] * 97
    r = TopK(tuple(scores), 3)
    for batch in (((95, huge), (96, -huge)), ((94, huge), (95, huge - 1)),
                  ((94, -huge), (95, -huge + 1), (0, huge + 1))):
        for i, value in batch:
            scores[i] = value
        ranking_state(r, scores, 3, r.apply(batch))

    # Grow a fixed cutoff to exactly 2m, then force a trim and a refill.
    r = TopK((0,) * 257, 15)
    scores = [0] * 257
    for ids, v, width in (((), 0, 32), (range(32, 64), 1, 64),
                          ((64,), 1, 32), (range(32, 65), -1, 32)):
        cmd = tuple((i, v) for i in ids)
        for i in ids:
            scores[i] = v
        ranking_state(r, scores, 15, r.apply(cmd))
        need(len(r._front) == width, "growth/trim/refill")

    class Probe(TopK):
        armed = False
        builds = 0

        def _rebuild(self, reserve):
            self.builds += 1
            return super()._rebuild(reserve)

        def __setattr__(self, field, value):
            super().__setattr__(field, value)
            if field == "_answer" and self.armed:
                self.armed = False
                raise Interrupted

    # Inject after the new top k is assigned, both in sorting and edit paths.
    initial = tuple(range(128))
    r = Probe(initial, 5)
    for batch in (((0, huge),), ((127, -huge),), tuple((i, huge) for i in range(32))):
        before = r.apply(())
        scores = list(initial)
        r.apply(((127, 129),))
        r.apply(((127, 127),))  # Auxiliary keys now exist.
        r.armed = True
        reject(Interrupted, r.apply, batch)
        need(r._scores == scores and r._front is None and r._keys is None, "rollback")
        need(r.apply(()) == before == ordered(scores)[:5], "rollback read")
        counts["rank_interrupts"] += 1

    # A bulk refresh below the boundary may still select again.
    r = Probe(initial, 32)
    r.apply(())
    before = r.builds
    low = tuple((i, -i - 1) for i in range(32))
    ranking_state(r, [-i - 1 for i in range(32)] + list(initial[32:]), 32, r.apply(low))
    counts["low_bulk_rebuilds"] = r.builds - before
    r = TopK(tuple(range(33, 0, -1)), 16)
    r.apply(())
    ranking_state(r, list(range(33, 1, -1)) + [3], 16, r.apply(((32, 3),)))
    counts["full_reserve_with_finite_cutoff"] = int(len(r._front) == 33 and r._floor is not None)

    # A displaced boundary value can remain as the current certificate. Once
    # the next refill supersedes it, no batch, stale key or old score may pin it.
    marker = int.from_bytes(bytes(range(241)), "big")
    start = sys.getrefcount(marker)
    r = TopK((0,) * 40, 1)
    original = ((23, marker),)
    before = sys.getrefcount(original)
    need(r.apply(original) == (23,), "marker admission")
    need(sys.getrefcount(original) == before, "batch tuple retained")
    del original
    need(r.apply(((23, marker + 1),)) == (23,), "marker advance")
    held = sys.getrefcount(marker) - start
    need(held == int(r._floor is marker), "old score retained beyond certificate")
    counts["retained_cutoff_slots"] = held
    need(r.apply(((23, 0),)) == (0,), "marker eviction")
    need(sys.getrefcount(marker) == start, "old score survived refill")
    return counts


def forbidden(*args):
    raise AssertionError("inspected opaque summary")


class Box:
    __slots__ = ("_parts", "__weakref__")
    __bool__ = __eq__ = __ne__ = __repr__ = __hash__ = __getattribute__ = forbidden
    __setattr__ = __delattr__ = forbidden

    def __init__(self, parts):
        object.__setattr__(self, "_parts", parts)


def parts(box):
    return object.__getattribute__(box, "_parts")


def verify_box(box, data):
    if not data:
        need(box is None, "empty lane identity")
        return
    even, odd, crlf, high_low = parts(box)
    rebuilt = bytearray(len(data))
    rebuilt[::2], rebuilt[1::2] = even, odd
    need(rebuilt == data, "bytes changed or reordered")
    for pair, count in ((b"\r\n", crlf), (b"\xff\x00", high_low)):
        need(2 * count == len(data) - len(data.replace(pair, b"")), "boundary count")


class Lanes:
    """Odd-length left operands switch the two right-hand byte lanes."""

    def __init__(self):
        self.handles = {}
        self.reset()

    def reset(self, stop=0):
        self.stop = stop
        self.consumed = self.scans = self.merges = 0

    def wrap(self, *items):
        box = Box(items)
        self.handles[id(box)] = ref(box)
        return box

    def scan(self, data):
        need(type(data) is bytes, "fragment type")
        self.scans += 1
        self.consumed += len(data)
        if self.scans + self.merges == self.stop:
            raise Interrupted
        if not data:
            return None
        return self.wrap(data[::2], data[1::2], data.count(b"\r\n"), data.count(b"\xff\x00"))

    def merge(self, a, b):
        self.merges += 1
        if self.scans + self.merges == self.stop:
            raise Interrupted
        if a is None:
            return b
        if b is None:
            return a
        e, o, r, s = parts(a)
        f, p, t, u = parts(b)
        odd = len(e) != len(o)
        cross = (e if odd else o)[-1:] + f[:1]
        return self.wrap(e + (p if odd else f), o + (f if odd else p),
                         r + t + (cross == b"\r\n"), s + u + (cross == b"\xff\x00"))

    def live(self):
        self.handles = {k: v for k, v in self.handles.items() if v() is not None}
        return set(self.handles)


def internal(version):
    ids = set()
    if version.answer is not None:
        ids.add(id(version.answer))
    if version.root is None:
        need(version.leaves is None, "old leaves retained")
        return ids
    leaves, width, data = version.leaves, version.width, version.data
    need(width >= 1024 and not width & (width - 1) and 4 * width <= len(data) <= 64 * width,
         "index width or hysteresis")
    need(len(leaves) <= 128, "too many leaves")
    need(all(width <= 2 * len(raw) < 3 * width for raw, _ in leaves), "leaf length")
    need(b"".join(raw for raw, _ in leaves) == data, "leaf partition")

    def visit(node, i, p):
        ids.add(id(node[1]))
        if len(node) == 2:
            need(node[1] is leaves[i][1] and node[0] == 1, "leaf summary")
            j, q = i + 1, p + len(leaves[i][0])
        else:
            need(len(node) == 4 and 3 * min(node[2][0], node[3][0]) >= node[0], "tree balance")
            split, pos = visit(node[2], i, p)
            j, q = visit(node[3], split, pos)
            need(j - i == node[0], "tree size")
        verify_box(node[1], data[p:q])
        return j, q

    need(version.root[1] is version.answer, "root summary")
    need(visit(version.root, 0, 0) == (len(leaves), len(data)), "tree coverage")
    del visit  # Break our recursive closure before checking leaf lifetimes.
    need(len(ids) == 2 * len(leaves) - 1 <= 255, "summary lifetime bound")
    return ids


class Session:
    def __init__(self, reducer, counts):
        self.callbacks = Lanes()
        self.engine = reducer(self.callbacks.scan, self.callbacks.merge)
        self.counts = counts
        self.saved = []

    def verify_lifetime(self, attached):
        extra = {id(box) for box, _ in self.saved if box is not None}
        need(self.callbacks.live() == attached | extra, "stale reference or missing live summary")

    def apply(self, data, save=False):
        obs = self.callbacks
        obs.reset()
        answer = self.engine.apply(memoryview(data).tobytes())
        verify_box(answer, data)
        need(obs.consumed <= len(data) and obs.scans <= 128 and obs.merges <= 127,
             "work bounds")
        state = self.engine._version
        need(state.data == data, "missing current document")
        retained = internal(state)
        self.verify_lifetime(retained)
        if save:
            self.saved.append((answer, data))
        self.counts["snapshots"] += 1
        self.counts["max_live"] = max(self.counts["max_live"], len(retained))
        self.counts["indexed"] += state.root is not None
        return obs.scans + obs.merges

    def clear(self):
        self.engine.clear()
        self.verify_lifetime(set())
        for old, raw in self.saved:
            verify_box(old, raw)
        self.counts["saved_replies"] += len(self.saved)
        self.saved.clear()

    def activate(self, data):
        for c in (3, 5, 0):
            self.apply(data[:-1] + bytes([data[-1] ^ c]))
        need(self.engine._version.root is not None, "activation missed")


def dense(session):
    # Retained 512-byte tail leaves reach the documented limit exactly.
    word = b"\r\n\xff\x00" * 1024
    session.activate(word)
    for i in range(120):
        word += bytes([i]) * 512
        session.apply(word)
    word = word[4096:]
    session.apply(word)
    for i in range(8):
        word += bytes([i + 120]) * 512
        session.apply(word)
    need(len(word) == 65536 and len(session.engine._version.leaves) == 128, "128 leaves")
    need(len(session.callbacks.live()) == 255, "255 attached summaries")
    # One further byte overflows 64w. New admission starts at a coarser scale.
    word += b"!"
    session.apply(word, save=True)
    need(session.engine._version.root is None, "upper width bound")
    session.apply(word[:-1] + b"?")
    session.apply(word, save=True)
    need(session.engine._version.width == 4096, "width transition")
    session.apply(word[:32769])
    session.apply(word[:16385])
    session.apply(word[:16384])
    need(session.engine._version.width == 4096, "lower width boundary")
    session.apply(word[:16383])
    need(session.engine._version.root is None, "below four widths")
    session.clear()
    session.verify_lifetime(set())


def interruption_matrix(session):
    base = Random(32091).randbytes(15361)
    edited = base[:7401] + b"\xff\x00\n\r" * 1201 + base[7564:]
    session.activate(base)
    length = session.apply(edited)
    need(length >= 5, "too few callback positions")
    session.clear()
    for stop in range(1, length + 1):
        session.activate(base)
        session.callbacks.reset(stop)
        reject(Interrupted, session.engine.apply, edited)
        need(session.apply(base) == 0, "interrupted update committed")
        need(session.apply(edited) == length, "retry changed work")
        session.clear()
        session.counts["callback_interrupts"] += 1


def search_windows(module, counts):
    """Observe bytes.find calls and argument widths on a dedicated stress case."""
    code = module._anchors.__code__
    spans = []
    def observe(frame, event, fn):
        if event == "c_call" and frame.f_code is code and fn.__name__ == "find":
            local = frame.f_locals
            spans.append(local["q"] - local["p"])

    base = b"".join(bytes([i]) * 1024 for i in range(32))
    saved = sys.getprofile()
    for pos in (0, 1, 4, 12, 23, 31):
        r = module.SnapshotReducer(len, int.__add__)
        for c in (1, 2, 0):
            r.apply(base[:-1] + bytes([base[-1] ^ c]))
        new = b"\xff" * (pos * 1024) + base[8192:9216] + b"\xfe" * ((31 - pos) * 1024)
        spans.clear()
        try:
            sys.setprofile(observe)
            result = r.apply(new)
        finally:
            sys.setprofile(saved)
        need(result == len(new) and spans and 0 < sum(spans) <= 4 * len(new), "search credit")
        counts["observed_finds"] += len(spans)
        counts["largest_probe_total"] = max(counts["largest_probe_total"], sum(spans))


def snapshot_audit(module):
    counts = Counter()
    session = Session(module.SnapshotReducer, counts)
    dense(session)
    interruption_matrix(session)
    blocks = (b"\xff\x00" * 512, b"\r\n" * 512)
    words = tuple(b"".join(bits) for bits in product(blocks, repeat=4))
    for a, b in product(words, repeat=2):
        session.activate(a)
        session.apply(b)
        session.clear()
        counts["block_transitions"] += 1

    rng = Random(370543)
    second = Session(module.SnapshotReducer, counts)
    for n in (4095, 4096, 4097, 32767, 32768, 32769, 65535, 65536, 65537,
              131071, 131072, 131073):
        data = rng.randbytes(n)
        if n >= 4096:
            session.activate(data)
        else:
            session.apply(data)
        for j in range(10):
            p = rng.randrange(len(data))
            delta = (0, 1, 511, 512, 513, 1023, 1024, 2048, 2049, 3277)[j]
            if j == 0:
                data = data[793:] + rng.randbytes(793)
            elif j == 7:
                data = data[p:] + data[:p]
            elif j == 9:
                data = rng.randbytes(n)
            else:
                data = data[:p] + rng.randbytes(delta) + data[p + delta // 3:]
            session.apply(data, save=j in (0, 3, 9))
            second.apply(data[::-1], save=j == 1)
        session.clear()
        second.clear()
    for raw in (b"", b"", b"x", bytes(4096), bytes(4094), bytes(32769), b"\n" * 100000):
        session.apply(raw, save=True)
    session.clear()
    second.clear()
    search_windows(module, counts)
    gc.collect()
    session.verify_lifetime(set())
    second.verify_lifetime(set())
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    args = parser.parse_args()
    need(sys.implementation.name == "cpython" and getattr(sys, "_is_gil_enabled", lambda: True)(),
         "use regular GIL CPython")
    ranking, a = load(args.root, "ranking")
    revisions, b = load(args.root, "revisions")
    print(json.dumps(dict(python=list(sys.version_info[:3]), ranking_sha256=a, revisions_sha256=b,
                          rank=rank_audit(ranking.TopK), snapshots=snapshot_audit(revisions)),
                     sort_keys=True))


if __name__ == "__main__":
    main()
