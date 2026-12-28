"""Contracts and independent controls for ranking and snapshot applications."""

import gc
import hashlib
from heapq import nlargest
from random import Random
import re


CODES = tuple((chr(64 + i // 26) if i >= 26 else "") + chr(65 + i % 26)
              for i in range(99))
FAMILY = dict(zip(CODES, ("RANK", "SNAP") * 50))
VISIBLE = (1, 2)
SEEDS = (4019287, 7632953)
METHODS = {
    "RANK": ("Sort", "Heap", "AP", "Special", "TopK"),
    "SNAP": ("Whole", "Positional", "V", "Special", "SnapshotReducer"),
}
ROUNDS = 10
LIMIT = 4_000_000
SCORE = 10**12


class Invalid(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Invalid(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def framed(parts):
    h = hashlib.sha256()
    for part in parts:
        h.update(len(part).to_bytes(8, "big"))
        h.update(part)
    return h.hexdigest()


def label(name):
    return type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name) is not None


def orders(code, seed):
    """A warm pass, then an odd Williams design with reversed partners."""
    rng = Random(int(digest(f"apps/{code}/{seed}".encode("ascii"))[:16], 16))
    names = list(METHODS[FAMILY[code]])
    rng.shuffle(names)
    warm = names.copy()
    rng.shuffle(names)
    rows = [[names[(i + j) % 5] for j in (0, 1, 4, 2, 3)] for i in range(5)]
    rows += [row[::-1] for row in rows]
    rng.shuffle(rows)
    return [warm, *rows]


def _rank(payload):
    need(type(payload) is tuple and len(payload) == 3, "rank payload")
    initial, k, batches = payload
    need(type(initial) is tuple and 256 <= len(initial) <= 8192, "initial length")
    n = len(initial)
    need(type(k) is int and 1 <= k <= n, "k")
    need(all(type(x) is int and -SCORE <= x <= SCORE for x in initial), "initial scores")
    need(type(batches) is tuple and 4 <= len(batches) <= 64, "batches")
    need(n * len(batches) <= 240000 and k * len(batches) <= 80000, "rank work")
    updates = 0
    for batch in batches:
        need(type(batch) is tuple, "batch")
        updates += len(batch)
        need(updates <= 60000, "update count")
        ids = set()
        for pair in batch:
            need(type(pair) is tuple and len(pair) == 2, "pair")
            i, v = pair
            need(type(i) is int and 0 <= i < n and i not in ids, "duplicate or invalid ID")
            need(type(v) is int and -SCORE <= v <= SCORE, "replacement")
            ids.add(i)

    # A fresh total ordering, spelling out the ID tie break.
    scores = list(initial)
    answers = []
    for batch in batches:
        for i, val in batch:
            scores[i] = val
        answers.append(tuple(sorted(range(n), key=lambda i: (-scores[i], i))[:k]))
    return answers, dict(n=n, k=k, updates=updates, requests=len(batches),
                         input=digest(ascii(payload).encode("ascii")),
                         output=framed(ascii(row).encode("ascii") for row in answers))


def _shape(value, level=0):
    need(level <= 8, "summary depth")
    kind = type(value)
    if kind is tuple:
        need(len(value) <= 8192, "summary width")
        for item in value:
            _shape(item, level + 1)
    elif kind is int:
        need(value.bit_length() <= 256, "summary integer")
    elif kind is str:
        need(len(value) <= 8192 and value.isascii(), "summary text")
    elif kind is bytes:
        need(len(value) <= 8192, "summary bytes")
    else:
        need(value is None or kind is bool, "summary type")


def stamp(value):
    _shape(value)
    raw = ascii(value).encode("ascii")
    need(len(raw) <= 8192, "summary repr")
    return raw


def _laws(scan, merge, documents):
    # Catch unaligned splits and lost empty identities without accessing future jobs.
    probes = (b"", b"\x00", b"\xff", b"abc\r\nX\n", bytes(range(256)) + b"\x00",
              documents[0], max(documents, key=len), documents[-1])
    for raw in probes:
        n = len(raw)
        expected = stamp(scan(raw))
        cuts = {0, n, n // 3, n // 2, min(n, 1), max(0, n - 1), min(n, 1025)}
        for p in sorted(cuts):
            a, b = scan(raw[:p]), scan(raw[p:])
            stamp(a)
            stamp(b)
            need(stamp(merge(a, b)) == expected, "split law")
        left = scan(raw[:n // 3])
        middle = scan(raw[n // 3:2 * n // 3])
        right = scan(raw[2 * n // 3:])
        need(stamp(merge(merge(left, middle), right)) == expected and
             stamp(merge(left, merge(middle, right))) == expected, "associativity")


def _snap(payload, app):
    need(type(payload) is tuple and 4 <= len(payload) <= 64, "snapshot count")
    need(all(type(b) is bytes and len(b) <= 131072 for b in payload), "snapshot")
    total = sum(map(len, payload))
    need(80000 <= total <= 1600000, "snapshot bytes")
    _laws(app.scan, app.merge, payload)
    answers = [stamp(app.scan(doc)) for doc in payload]
    return answers, dict(requests=len(payload), total_bytes=total,
                         max_bytes=max(map(len, payload)), input=framed(payload),
                         output=framed(answers))


def prepare(app, family, seed):
    stream = app.cases(seed)
    need(type(stream) is dict and len(stream) == 1, "one named job")
    (name, payload), = stream.items()
    need(label(name), "application name")
    expected, meta = _rank(payload) if family == "RANK" else _snap(payload, app)
    return name, payload, expected, meta


def fresh(family, payload):
    if family == "RANK":
        initial, k, batches = payload
        return tuple(iter(initial)), k, tuple(tuple((i, v) for i, v in group)
                                             for group in batches)
    copies = {}
    out = []
    for b in payload:
        offset = id(b)
        if offset not in copies:
            copies[offset] = memoryview(b).tobytes()
        out.append(copies[offset])
    return tuple(out)


def compare(family, answers, expected):
    need(len(answers) == len(expected), "reply count")
    if family == "RANK":
        for a, b in zip(answers, expected):
            need(type(a) is tuple and len(a) == len(b) and
                 all(type(i) is int for i in a) and a == b, "ordered rank answer")
    else:
        for a, b in zip(answers, expected):
            need(stamp(a) == b, "snapshot answer")


class _Rank:
    __slots__ = ("scores", "k", "ids", "heap", "last")

    def __init__(self, initial, k, heap):
        self.scores = list(initial)
        self.k = k
        self.ids = range(len(initial))
        self.heap = heap
        self.last = None

    def apply(self, batch):
        scores = self.scores
        for i, value in batch:
            scores[i] = value
        if self.heap:
            if batch or self.last is None:
                self.last = tuple(nlargest(self.k, self.ids, key=scores.__getitem__))
            return self.last
        return tuple(sorted(self.ids, reverse=True, key=scores.__getitem__)[:self.k])


class _Whole:
    __slots__ = ("apply",)

    def __init__(self, scan):
        self.apply = scan


class _Positional:
    __slots__ = ("scan", "merge", "leaves", "data", "answer")

    def __init__(self, scan, merge):
        self.scan, self.merge = scan, merge
        self.leaves = []
        self.data = self.answer = None

    def apply(self, data):
        if data == self.data:
            return self.answer
        leaves = []
        old = self.leaves
        for i, p in enumerate(range(0, len(data), 4096)):
            raw = data[p:p + 4096]
            leaves.append(old[i] if i < len(old) and old[i][0] == raw else (raw, self.scan(raw)))
        answer = leaves[0][1] if leaves else self.scan(data)
        for i in range(1, len(leaves)):
            answer = self.merge(answer, leaves[i][1])
        self.data, self.answer, self.leaves = data, answer, leaves
        return answer


def _rank_engine(mods, app, name, initial, k):
    if name == "TopK":
        return mods.ranking.TopK(initial, k)
    mods.ranking._validate_initial(initial, k)
    if name == "AP":
        return mods.ap.make((initial, k))
    if name == "Special":
        return app.special(initial, k)
    return _Rank(initial, k, name == "Heap")


def _snap_engine(mods, app, name):
    if name == "SnapshotReducer":
        return mods.revisions.SnapshotReducer(app.scan, app.merge)
    if name == "Whole":
        return _Whole(app.scan)
    if name == "Positional":
        return _Positional(app.scan, app.merge)
    if name == "V":
        return mods.v.make(app.scan, app.merge)
    return app.special()


def execute(mods, app, family, name, payload, tick):
    """All constructors, input checks, requests and engine release are charged."""
    rank = family == "RANK"
    if rank:
        initial, k, requests = payload
        check = mods.ranking._validate_updates
    else:
        requests = payload
    control = name != METHODS[family][-1]
    if tick is not None:
        gc.collect(0)
        start = tick()
    engine = (_rank_engine(mods, app, name, initial, k) if rank else
              _snap_engine(mods, app, name))
    apply = engine.apply
    replies = []
    for i, request in enumerate(requests):
        if control:
            if rank:
                if type(request) is not tuple:
                    raise TypeError("batch")
                if request:
                    check(initial, request)
            elif type(request) is not bytes:
                raise TypeError("snapshot")
        replies.append(apply(request))
        if i == 0 and tick is not None:
            ready = tick()
    del apply, engine
    if tick is None:
        return replies, None
    stop = tick()
    need(start < ready <= stop, "clock resolution")
    return replies, [stop - start, ready - start]
