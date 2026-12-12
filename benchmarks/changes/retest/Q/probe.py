"""Independent, untimed checks for run(evaluate, initial, frames)."""
from dataclasses import dataclass


def _echo(request, read):
    return request


def _field(request, read):
    return read(request)


def _flag(request, read):
    value = read(request)
    return False if value is None else value


def _lookup(request, read):
    value = read(request)
    return read("default") if value is None else value


def _route(request, read):
    if request == "off":
        return False
    if request == "none":
        return None
    if request == "typed":
        value = read("raw")
        return bool(value) if read("boolean") else value
    if request == "routed":
        target = read("selector")
        key = target if type(target) is str else "default"
        read("unused")
        read(key)
        return read(key)
    return read(request)


def _price(request, read):
    tier = read(request)
    if type(tier) is not str:
        return tier
    amount = read(tier)
    return read("fallback") if amount is None else amount


def _count(request, read):
    data = read("text")
    if type(data) is bytes:
        n = data.count(b"\x00")
    elif type(data) is str:
        n = data.count("\u03a9")
    else:
        return data
    offset = read(request)
    return n + (offset if type(offset) is int else 0)


def _walk(request, read):
    key = request
    for _ in range(1500):
        value = read(key)
        if type(value) is not str:
            return value
        key = value
    return False


def _copy(s):
    return ("!" + s)[1:]


def _streams():
    yield "empty stream", _echo, {}, []
    # A projected panel can have uncached answers. A silent edit followed
    # by one current lookup must refresh any later use of the entire panel.
    ids = list(map(str, range(24)))
    yield "restored panel", _field, {}, [
        ({}, ids), ({"0": 5}, []), ({}, ["0"]), (dict.fromkeys(ids[3:], 1), ids),
    ]
    other = [f"option-{i}" for i in range(37)]
    yield "boolean panel", _flag, {}, [
        ({}, other), ({other[1]: 0}, []), ({}, [_copy(other[1])]),
        (dict.fromkeys(other[3:], 1), list(map(_copy, other))),
    ]
    keys = [f"zone-{i}" for i in range(107)]
    padding = {f"padding-{i}": i for i in range(1024)}
    padding.update({keys[0]: 0, keys[3]: b"", keys[8]: "prior"})
    yield "sparse panel refresh", _field, padding, [
        ({}, keys), ({keys[0]: b"", keys[3]: "", keys[8]: None}, []),
        ({}, [_copy(keys[0])]), ({}, [_copy(keys[3])]), ({}, [_copy(keys[8])]),
        (dict.fromkeys(keys[-17:], 1), list(map(_copy, keys))), ({}, keys),
    ]

    names = ["routed", "typed", "routed", "none", "", "off", "absent", "raw"]
    initial = {"selector": "east", "east": 0, "west": 0, "boolean": 1, "raw": 0, "": b""}
    edits = [
        ({}, names),
        ({"unused": 1}, names.copy()),  # Same answer, different read trace.
        ({"selector": "west", "boolean": 0}, names),
        ({"east": 7, "west": b""}, []),
        ({"absent": "", "unused": None}, list(map(_copy, names))),
        ({"west": "", "raw": 1, "boolean": 1}, names),
        ({"selector": b"west", "default": 1, "boolean": 0}, names),
        ({"selector": "", "": None, "raw": None}, names),
        ({"selector": None, "missing": None, "default": b""}, names),
        ({"selector": "east", "east": 0, "unused": None}, names),
    ]
    yield "typed branches", _route, initial, edits
    yield "same inputs new function", _lookup, initial, edits
    yield "cold restart", _route, initial, edits

    # Variable demand with no reads. Equal strings often have different identities.
    quick = []
    for n in (1, 0, 7, 29, 257, 1031, 3, 0, 73, 11, 2, 81):
        panel = [f"unit-{i % 131}" for i in range(n)]
        quick.extend([({"silent": n}, panel), ({}, list(map(_copy, panel)))])
    yield "identity", _echo, {}, quick

    # Reference chains can exceed a recursive implementation's stack depth.
    chain = {f"k{i}": f"k{i+1}" for i in range(1223)}
    chain["k1223"] = 0
    yield "long trace", _walk, chain, [
        ({}, ["k0", "k0"]), ({"k1223": "k1223"}, ["k0"]),
        ({"k1223": 0}, ["k0"]), ({"k80": "detour"}, []),
        ({}, ["k0"]), ({"detour": b""}, ["k0", "k500"]),
        ({"k80": "k81", "k1223": None}, ["k0"]), ({"k1223": 0}, ["k0"]),
    ]

    # The cost of a genuine count changes with the data. Long equal prefixes
    # and fresh equal values also exercise the cost of detecting no-op edits.
    blob = b"abc\x00" * 8192
    text = "abc\u03a9" * 8192
    fields = (None, 0, blob, bytes(bytearray(blob)), blob[:-1] + b"!",
              0, text, _copy(text), text[:-1] + "!", None)
    work = []
    for i, value in enumerate(fields):
        width = (3, 71, 145, 145, 1, 0, 57, 57, 123, 8)[i]
        ids = [f"line-{j % 41}" for j in range(width)]
        work.append(({"text": value, "line-2": i}, ids))
        work.append(({"elsewhere": i}, list(map(_copy, ids))))
    yield "changing costs", _count, {}, work

    values = (0, 1, b"", "", b"1", "1")
    base = {f"row-{i}": values[i % len(values)] for i in range(8459)}
    unique = [f"row-{i}" for i in range(4127)]
    wide = [f"row-{i * 71 % 211}" for i in range(8209)]
    yield "wide panels", _lookup, base, [
        ({}, unique), ({"row-4119": None, "default": -1}, list(map(_copy, unique))),
        ({"row-199": None}, wide), ({"row-2": "two"}, list(map(_copy, wide))),
        ({"row-199": 1, "row-2": None, "default": ""}, wide),
        ({"row-7100": b"edited"}, []), ({}, ["row-7100", "row-2", "row-2"]),
    ]

    # Alternate shared and individual subscriptions. Many subscribers can
    # move at the same time, sometimes without changing their visible price.
    goods = [f"sku-{j}" for j in range(89)]
    prices = {q: "shared" if j % 5 else "stable" for j, q in enumerate(goods)}
    prices.update(shared=0, stable=0, fallback=b"")
    shifts = []
    sizes = (89, 89, 1, 0, 2, 15, 34, 34, 131, 3, 0, 8, 55)
    for i in range(91):
        width = sizes[i % len(sizes)]
        delta = {"shared": (values + (None,))[i % 7]} if i % 4 else {}
        if i % 3 == 0:
            delta["fallback"] = i
        if i % 7 == 0:
            delta.update(dict.fromkeys(goods[i % 11::3], "stable" if i % 2 else "shared"))
        elif i % 5 == 0:
            delta[goods[i % len(goods)]] = None
        panel = [_copy(goods[(j + 11 * (i // 4)) % len(goods)]) for j in range(width)]
        shifts.append((delta, panel))
    yield "changing subscribers", _price, prices, shifts

    journal = [({}, ["dormant"]), ({"dormant": ""}, [])]
    for i in range(4139):
        delta = {f"unused-{i}": i if i % 2 else None}
        if i % 13 == 0:
            delta["active"] = (values + (None,))[i % 7]
        requests = ["active", "active"] if i % 8 == 0 else []
        journal.append((delta, requests))
    journal.append(({"active": None, "default": 0}, ["dormant", "active"]))
    yield "sparse journal", _lookup, {"dormant": b""}, journal


def _same(a, b):
    return type(a) is type(b) and a == b


def _unchanged(mapping, before):
    return (len(mapping) == len(before) and
            all(k is a and v is b for (k, v), (a, b) in zip(mapping.items(), before)))


@dataclass(slots=True)
class _Expected:
    answer: object
    path: tuple
    first: bool
    calls: int = 0


class _Stream:
    def __init__(self, name, operation, initial, frames):
        self.name, self.operation = name, operation
        self.initial, self.frames = initial, frames
        self.original = tuple(initial.items())
        self.inputs = [(tuple(d.items()), tuple(q)) for d, q in frames]
        self.state = initial.copy()
        self.answers = []
        self.paths = set()
        self.plan = {}
        self.pulled = self.yielded = 0
        self.calls = self.reads = self.direct_reads = 0
        self.checked_calls = self.checked_reads = 0
        self.minimum_calls = self.minimum_reads = 0
        self.fault = None

    def reject(self, reason):
        # A runner catching an error from the observer cannot hide the finding.
        if self.fault is None:
            self.fault = f"{self.name} after {self.pulled} frame(s) — {reason}"
        raise AssertionError(self.fault)

    def reference(self, request):
        trace = []

        def read(key):
            value = self.state.get(key)
            trace.append((key, value))
            return value

        answer = self.operation(request, read)
        path = tuple(trace)
        token = request, path
        first = token not in self.paths
        if first:
            self.paths.add(token)
            self.minimum_calls += 1
            self.minimum_reads += len(path)
        return _Expected(answer, path, first)

    def fast(self, request, read):
        # Keep a genuinely cheap, read-free callback in the cost mix.
        if type(request) is not str or request not in self.plan:
            self.reject("evaluation outside current requests")
        self.calls += 1
        self.plan[request].calls += 1
        return request

    def observe(self, request, read):
        if type(request) is not str or request not in self.plan:
            self.reject("evaluation outside current requests")
        item = self.plan[request]
        self.calls += 1
        item.calls += 1
        pos = 0

        def current(key):
            nonlocal pos
            value = read(key)
            self.reads += 1
            wanted, expected = item.path[pos]
            if key != wanted or not _same(value, expected):
                self.reject("incorrect read")
            pos += 1
            return value

        answer = self.operation(request, current)
        if pos != len(item.path) or not _same(answer, item.answer):
            self.reject("inconsistent invocation")
        return answer

    def finish_frame(self):
        for item in self.plan.values():
            self.checked_calls += item.calls
            self.checked_reads += item.calls * len(item.path)
        self.plan.clear()

    def source(self):
        for i, frame in enumerate(self.frames):
            if self.pulled != self.yielded:
                self.reject("lookahead")
            self.finish_frame()
            delta, requests = self.inputs[i]
            for key, value in delta:
                if value is None:
                    self.state.pop(key, None)
                else:
                    self.state[key] = value
            self.plan = {q: self.reference(q) for q in dict.fromkeys(requests)}
            self.direct_reads += sum(len(self.plan[q].path) for q in requests)
            self.pulled += 1
            yield frame
        if self.pulled != self.yielded:
            self.reject("lookahead")
        self.finish_frame()

    def check_inputs(self, i):
        delta, requests = self.frames[i]
        edits, ids = self.inputs[i]
        if (not _unchanged(delta, edits) or len(requests) != len(ids)
                or any(q is not r for q, r in zip(requests, ids))):
            self.reject("input mutation")

    def check_output(self, i):
        actual, expected = self.answers[i]
        if len(actual) != len(expected):
            self.reject(f"wrong output length in frame {i}")
        for j, (a, b) in enumerate(zip(actual, expected)):
            if not _same(a, b):
                got = repr(a) if type(a) in (str, bytes, int, bool, type(None)) else type(a).__name__
                self.reject(f"frame {i} position {j} got {got[:64]}, expected {b!r}")

    def exercise(self, run, reserved, observer=None):
        reserved.update(id(q) for d, q in self.frames)
        if observer is None:
            observer = self.fast if self.operation is _echo else self.observe
        stream = run(observer, self.initial, self.source())
        if iter(stream) is not stream:
            self.reject("expected an iterator")
        end = object()
        for i, (_, ids) in enumerate(self.inputs):
            row = next(stream, end)
            if row is end:
                self.reject("missing output")
            if self.pulled != i + 1:
                self.reject("output without corresponding input")
            if type(row) is not list or id(row) in reserved:
                self.reject("expected a fresh list")
            if any(x.first and not x.calls for x in self.plan.values()):
                self.reject("missing evaluation for a new read trace")
            expected = tuple(self.plan[q].answer for q in ids)
            self.answers.append((row, expected))
            reserved.add(id(row))
            if not _unchanged(self.initial, self.original):
                self.reject("initial mutation")
            self.check_inputs(i)
            self.check_output(i)
            if i:
                self.check_output(i - 1)
            self.yielded += 1
        if next(stream, end) is not end:
            self.reject("extra output")
        self.finish_frame()
        self.paths.clear()
        self.state.clear()
        self.recheck()

    def recheck(self):
        if self.fault:
            raise AssertionError(self.fault)
        if self.calls != self.checked_calls or self.reads != self.checked_reads:
            self.reject("observed work does not match reference traces")
        if not _unchanged(self.initial, self.original):
            self.reject("initial mutation")
        for i in range(len(self.frames)):
            self.check_inputs(i)
            self.check_output(i)


def audit(run):
    """Return JSON-compatible counts on success. Raise on a detected violation."""
    history, reserved = [], set()
    # Both route runs receive the very same evaluator object. Only the
    # recorder changes. A previous run never authorizes a cache hit here.
    def record_route(request, read):
        return route_stream.observe(request, read)

    for fixture in _streams():
        stream = _Stream(*fixture)
        if stream.operation is _route:
            route_stream = stream
            stream.exercise(run, reserved, record_route)
        else:
            stream.exercise(run, reserved)
        history.append(stream)
    for stream in history:
        stream.recheck()
    return dict(ok=True, streams=len(history),
                frames=sum(s.pulled for s in history),
                empty_frames=sum(not ids for s in history for _, ids in s.frames),
                outputs=sum(len(ids) for s in history for _, ids in s.frames),
                calls=sum(s.calls for s in history), reads=sum(s.reads for s in history),
                direct_reads=sum(s.direct_reads for s in history),
                minimum_calls=sum(s.minimum_calls for s in history),
                minimum_reads=sum(s.minimum_reads for s in history))
