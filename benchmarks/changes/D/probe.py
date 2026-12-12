"""Independent, generated contract checks for a streaming evaluator."""


def _value(request, read):
    """The answer depends only on the request and the current reads."""
    if request == "route":
        lane = read("route")
        if type(lane) is not str:
            return read("fallback")
        dest = read("to/" + lane)
        if type(dest) is str:
            return read(dest)
        return read("backup/" + lane) if dest is None else dest
    if request == "flag":
        present = read("x") is not None
        return int(present) if read("mode") == "number" else present
    if request == "twice":
        read("echo")
        return read("echo")
    if request == "balance":
        a, b = read("left"), read("right")
        return a - b if type(a) is int and type(b) is int else None
    if request == "marker":
        read("ignored")
        return "ok"
    if request == "constant":
        return b""
    return read(request)


def _mirror(request, read):
    return request


def _streams():
    yield "no-frames", {}, []
    repeated = ["x", "flag", "constant", "x"]
    base = {}
    yield "set", base, [({"x": 0}, repeated)]
    yield "reset", base, [({}, repeated)]
    yield "other", {"x": b""}, [({}, repeated)]
    blank, edit = [], {"x": ""}
    yield "empty", {}, [
        ({}, blank), ({}, blank), ({"x": None}, blank), ({}, repeated),
        (edit, repeated), (edit, repeated), ({"x": None}, repeated),
        (edit, repeated), ({"x": None}, blank), (edit, repeated),
    ]

    # Both routes initially give 7. The next change must follow the new
    # branch even though switching branches left the answer unchanged.
    initial = {"route": "A", "to/A": "left", "to/B": "right",
               "left": 7, "right": 7, "echo": 0, "x": 0}
    query = ["route", "flag", "balance", "route", "twice", "marker", "x"]
    yield "branches", initial, [
        ({}, query),
        ({"route": "B"}, query),
        ({"right": 8}, []),
        ({}, query),
        ({"left": 8, "right": 7, "ignored": "visible"}, query),
        ({"to/B": "never"}, query),
        ({"never": None}, []),
        ({"never": b"", "echo": b"", "mode": "number"}, query),
        ({"never": "", "echo": "", "x": None}, query),
        ({"never": None, "mode": None}, query),
        ({"to/B": None}, query),
        ({"backup/B": -1, "route": "B"}, query),
        ({"route": b"B", "fallback": 2**90}, query),
        ({"route": None, "fallback": None}, query),
        ({"route": "", "to/": "", "": -2**88}, query),
        ({"route": "A", "to/A": "left", "left": -6, "right": -8}, query),
        ({"left": 7, "right": 7, "echo": 0, "x": 0}, query),
        ({}, []),
    ]
    ids = ["", "é", "e\u0301", "a\0b", "1", "01", "a", "A", "route"]
    values = ["", b"", 0, -1, 1, "1", b"1", -2**100, "A"]
    equal_ids = [s.encode().decode() for s in ids]
    yield "labels", {}, [
        (dict(zip(ids, values)), ids + equal_ids[::-1]),
        ({}, equal_ids * 17),
        ({s: None for s in ids}, ids),
        (dict(zip(ids, reversed(values))), ids[::-1] + equal_ids),
    ]
    yield "journal", {"route": "A", "sleep": 19}, list(_journal())
    yield "revisit", base, [({}, repeated), ({"x": 0}, repeated)]


def _journal():
    # Cross several powers of two. Revisit old keys after long silent gaps.
    for step in range(2053):
        lane = "ABCD"[(step // 3) % 4]
        new = "cell/" + str(step % 257)
        old = "cell/" + str((step - 113) % 257)
        value = (None, 0, "", b"", -step, str(step), bytes([step % 256]))[step % 7]
        delta = {new: value, "route": lane, "to/" + lane: old, "x": value}
        if step % 17 == 0:
            delta["mode"] = "number" if step % 2 else None
        if step % 23 == 0:
            delta["to/" + lane] = None
        if step % 29 == 0:
            delta = {}
        if step % 11 == 0:
            requests = []
        elif step % 3 == 0:
            requests = ["route", old, "flag", "route", new]
        else:
            requests = [new, "route", "flag"]
        if step in (1, 2052):
            requests.extend(["sleep", "sleep"])
        if step == 1023:
            delta["sleep"] = b"changed"
            requests = []
        yield delta, requests


def _same(left, right):
    if len(left) != len(right):
        return False
    for a, b in zip(left, right):
        if type(a) is not type(b) or a != b:
            return False
    return True


def _mapping(data, saved):
    if len(data) != len(saved):
        return False
    for (k, v), (key, value) in zip(data.items(), saved.items()):
        if type(k) is not str or k != key or type(v) is not type(value) or v != value:
            return False
    return True


def _verify(record):
    tag, delta, requests, entries, ids, result, expected = record
    if not _mapping(delta, entries) or not _same(requests, ids):
        raise AssertionError(tag + " mutated frame input")
    if len(result) != len(expected):
        raise AssertionError(tag + " wrong or changed output length")
    for i, (actual, wanted) in enumerate(zip(result, expected)):
        if type(actual) is not type(wanted) or actual != wanted:
            raise AssertionError(
                f"{tag} wrong or changed output at index {i} for {ids[i]!r}, expected {wanted!r}"
            )


class _Observer:
    def __init__(self):
        self.results = []
        self.initials = []
        self.occupied = set()
        self.allowed = ()
        self.problem = None
        self.calls = self.reads = self.requests = self.empty = 0

    def reject(self, reason):
        # A caught monitor exception must not turn a failed check into a pass.
        self.problem = self.tag + " " + reason
        raise AssertionError(self.problem)

    def clean(self):
        if self.problem is not None:
            raise AssertionError(self.problem)

    def callbacks(self, value):
        def evaluate(request, read):
            return self.monitored(value, request, read)

        return evaluate, value

    def check_inputs(self, when):
        initial, original, delta, entries, requests = self.inputs
        if (not _mapping(initial, original) or not _mapping(delta, entries)
                or not _same(requests, self.allowed)):
            self.reject("input changed " + when)

    def monitored(self, value, request, read):
        if type(request) is not str or request not in self.allowed:
            self.reject("evaluation outside current requests")
        self.check_inputs("during evaluation")
        self.calls += 1

        def checked(key):
            self.reads += 1
            try:
                actual = read(key)
            except Exception:
                self.reject(f"failed read of {key!r} for {request!r}")
            wanted = self.state.get(key)
            if type(actual) is not type(wanted) or actual != wanted:
                self.reject(f"incorrect current read of {key!r} for {request!r}")
            return actual

        return value(request, checked)

    def drive(self, run, callbacks, name, initial, frames):
        evaluate, oracle = callbacks
        saved = initial.copy()
        self.initials.append((name, initial, saved))
        self.state = initial.copy()
        self.allowed = ()
        self.tag = name
        self.pulled = 0
        self.permit = 1
        snapshots = [(d.copy(), q.copy()) for d, q in frames]
        self.occupied.update(id(q) for _, q in frames)

        def source():
            for i, pair in enumerate(frames):
                if self.pulled >= self.permit:
                    self.reject("read ahead")
                self.pulled += 1
                self.tag = f"{name}[{i}]"
                entries, ids = snapshots[i]
                self.inputs = initial, saved, pair[0], entries, pair[1]
                for k, v in entries.items():
                    if v is None:
                        self.state.pop(k, None)
                    else:
                        self.state[k] = v
                self.allowed = ids
                yield pair

        stream = run(evaluate, initial, source())
        self.clean()
        if not _mapping(initial, saved):
            self.reject("mutated initial")
        if self.pulled:
            self.check_inputs("on return from run")
        if iter(stream) is not stream:
            self.reject("run did not return an iterator")
        if self.pulled:
            self.check_inputs("after iter")
        start = len(self.results)
        retained, answers = [], []
        for i, (delta, requests) in enumerate(frames):
            self.permit = i + 1
            try:
                result = next(stream)
            except StopIteration:
                self.reject("missing frame output")
            self.clean()
            if self.pulled != i + 1:
                self.reject("output before consuming its frame")
            if not isinstance(result, list) or id(result) in self.occupied:
                self.reject("expected a fresh output list")
            self.occupied.add(id(result))
            entries, ids = snapshots[i]
            expected = [oracle(q, self.state.get) for q in ids]
            self.requests += len(ids)
            self.empty += not ids
            record = (self.tag, delta, requests, entries, ids, result, expected)
            _verify(record)
            if not _mapping(initial, saved):
                self.reject("mutated initial")
            if i:
                _verify(self.results[-1])
                if i > 1:
                    _verify(self.results[start])
            self.results.append(record)
            retained.append(result)
            answers.append(expected)
            # A C-level equality check also spots temporary corruption deep
            # in the stream. Verify a discrepancy with exact comparisons.
            if retained != answers:
                for old in self.results[start:]:
                    _verify(old)

        try:
            next(stream)
        except StopIteration:
            pass
        else:
            self.reject("extra output")
        self.allowed = ()
        self.clean()
        if not _mapping(initial, saved):
            self.reject("mutated initial")
        for item in self.results[start:]:
            _verify(item)

    def finish(self):
        for name, initial, saved in self.initials:
            if not _mapping(initial, saved):
                raise AssertionError(name + " mutated initial")
        for item in self.results:
            _verify(item)
        return {"ok": True, "streams": len(self.initials), "frames": len(self.results),
                "empty_requests": self.empty, "requests": self.requests,
                "evaluations": self.calls, "reads": self.reads}


def audit(run):
    """Return JSON-compatible counts or raise on a contract violation."""
    watch = _Observer()
    callbacks = watch.callbacks(_value)  # Same callback across independent runs.
    for name, initial, frames in _streams():
        watch.drive(run, callbacks, name, initial, frames)
    # Same state and IDs as the last frame, but a different pure function.
    watch.drive(run, watch.callbacks(_mirror), "mirror", {"x": 0},
                [({}, ["x", "flag", "constant", "x"])])
    return watch.finish()
