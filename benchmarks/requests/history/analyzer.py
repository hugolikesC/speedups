"""Offline call and evidence accounting for deterministic nested questions."""

_MISSING = object()


def _same(a, b):
    return a is b or (type(a) is type(b) and a == b)


def _payload(value):
    if type(value) is str:
        return 4 * len(value)
    if type(value) is bytes:
        return len(value)
    return 0


class _Trace:
    __slots__ = ("ops", "reads", "asks")

    def __init__(self):
        self.ops = {}  # First use order. ~i is an input, q is a child.
        self.reads = self.asks = 0


class _Cost:
    def __init__(self):
        self.calls = self.reads = self.asks = 0
        self.verify_reads = self.verify_asks = 0

    def run(self, trace):
        self.calls += 1
        self.reads += trace.reads
        self.asks += trace.asks

    def probe(self, code):
        if code < 0:
            self.verify_reads += 1
        else:
            self.verify_asks += 1

    def totals(self, name, requests, reached):
        return {
            name + "_calls": self.calls,
            name + "_hits": reached - self.calls,
            name + "_compute_reads": self.reads,
            name + "_compute_asks": self.asks,
            name + "_verify_reads": self.verify_reads,
            name + "_verify_asks": self.verify_asks,
            # Every reached question has one cold frame lookup.
            name + "_memo_hits": requests + self.asks + self.verify_asks - reached,
        }


class _Step:
    """A single next operation. Allocate a branch map only on divergence."""
    __slots__ = ("code", "last", "out")

    def __init__(self, code, value, out):
        self.code = code
        self.last = value
        self.out = out  # Step, scalar answer, or typed value -> continuation.


class _Evidence:
    def __init__(self, max_refs, max_payload):
        self.max_refs = max_refs
        self.max_payload = max_payload
        self.last, self.history = _Cost(), _Cost()
        self.roots = {}
        self.latest = {}  # q -> reference count of its latest retained path
        self.last_refs = self.peak = 0
        self.refs = self.payload = self.traces = self.unshared = 0
        self.ref_skips = self.payload_skips = 0

    def _insert(self, q, fork, suffix, answer, size):
        # A new observation edge per suffix entry and one terminal answer.
        # Check both budgets before changing the tree, even for empty paths.
        delta = len(suffix) + 1
        if self.refs + delta > self.max_refs:
            self.ref_skips += 1
            return False
        charge = _payload(answer) + sum(_payload(v) for _, v in suffix)
        if self.payload + charge > self.max_payload:
            self.payload_skips += 1
            return False

        path = answer
        for code, value in reversed(suffix):
            path = _Step(code, value, path)
        if fork is None:
            self.roots[q] = path
        else:
            # The first operation of this suffix already has a test node.
            # Install only its new outgoing value and continuation.
            if type(fork.out) is not dict:
                fork.out = {(type(fork.last), fork.last): fork.out}
            fork.last = path.last
            fork.out[type(path.last), path.last] = path.out
        self.refs += delta
        self.payload += charge
        self.traces += 1
        self.unshared += size
        return True

    def observe(self, q, trace, answer):
        size = len(trace.ops) + 1
        previous = self.latest.get(q, 0)
        last_hit = bool(previous)
        node = self.roots.get(q, _MISSING)
        fork = None
        suffix = trace.ops.items()
        if node is not _MISSING:
            # Earlier answers determine each next operation. Charge each
            # policy up to and including its own first mismatching probe.
            it = iter(suffix)
            for code, value in it:
                if type(node) is not _Step or code != node.code:
                    raise ValueError("inconsistent next observation")
                self.history.probe(code)
                equal = _same(value, node.last)
                if last_hit:
                    self.last.probe(code)
                    last_hit = equal
                if type(node.out) is dict:
                    child = node.out.get((type(value), value), _MISSING)
                else:
                    child = node.out if equal else _MISSING
                if child is _MISSING:
                    fork = node
                    suffix = [(code, value), *it]
                    break
                # Along the last path these marks always refer to the same
                # invocation. An off-path mark cannot turn a miss into a hit.
                if not equal:
                    node.last = value
                node = child
            else:
                if not _same(node, answer):
                    raise ValueError("inconsistent answer for identical evidence")
                suffix = None

        if suffix is not None:
            self.history.run(trace)
            last_hit = False
            if not self._insert(q, fork, suffix, answer, size):
                # Do not represent an older path as the most recent trace.
                size = 0
        if not last_hit:
            self.last.run(trace)
        if size != previous:
            self.last_refs += size - previous
            self.peak = max(self.peak, self.last_refs)
            if size:
                self.latest[q] = size
            else:
                self.latest.pop(q, None)


class _Run:
    """Only the fresh evaluator actually invokes the opaque computation."""

    def __init__(self, initial, compute, evidence):
        self.inputs = list(initial)
        self.compute = compute
        self.evidence = evidence
        self.direct = _Cost()
        self.active = None
        self.observations = 0

    def _read(self, i):
        value = self.inputs[i]
        self.active.reads += 1
        self.active.ops[~i] = value
        return value

    def _ask(self, q):
        value = self.resolve(q)
        self.active.asks += 1
        self.active.ops[q] = value
        return value

    def resolve(self, q):
        value = self.memo.get(q, _MISSING)
        if value is _MISSING:
            caller = self.active
            self.active = trace = _Trace()
            value = self.compute(q, self._read, self._ask)
            self.active = caller
            self.direct.run(trace)
            self.observations += len(trace.ops)
            self.evidence.observe(q, trace, value)
            self.memo[q] = value
        return value

    def frame(self, edits, requests):
        for i, value in edits.items():
            self.inputs[i] = value
        self.memo = {}
        return tuple(map(self.resolve, requests))


def analyze(sample, expected=None, *, max_refs=1_000_000, max_payload=64 << 20):
    """Count direct, last-trace and historical work in one forward pass.

    Optionally check ordered replies against validate_workload(sample).
    A zero 'complete' flags capped replay counts. Direct answers are always
    evaluated. Limits count evidence references and charged payload bytes.
    """
    initial, count, compute, frames = sample
    if any(type(n) is not int or n < 0 for n in (max_refs, max_payload)):
        raise ValueError("limits must be nonnegative integers")
    if expected is not None and len(expected) != len(frames):
        raise ValueError("wrong number of expected frames")
    evidence = _Evidence(max_refs, max_payload)
    run = _Run(initial, compute, evidence)
    requests = 0
    for frame, (edits, roots) in enumerate(frames):
        reply = run.frame(edits, roots)
        requests += len(reply)
        if expected is not None:
            wanted = expected[frame]
            if type(wanted) is not tuple or len(wanted) != len(reply):
                raise ValueError(f"wrong reply shape at frame {frame}")
            for position, value in enumerate(reply):
                if not _same(value, wanted[position]):
                    raise ValueError(f"reply mismatch at frame {frame}, request {position}")

    reached = run.direct.calls
    result = {
        "frames": len(frames),
        "questions": count,
        "requests": requests,
        "observations": run.observations,
        "last_traces": len(evidence.latest),
        "last_refs": evidence.last_refs,
        "last_peak_refs": evidence.peak,
        "history_traces": evidence.traces,
        "history_edges": evidence.refs - evidence.traces,
        "history_refs": evidence.refs,
        "history_unshared_refs": evidence.unshared,
        "history_payload_charge": evidence.payload,
        "history_extra_hits": evidence.last.calls - evidence.history.calls,
        "ref_skips": evidence.ref_skips,
        "payload_skips": evidence.payload_skips,
        "complete": int(not (evidence.ref_skips or evidence.payload_skips)),
    }
    result.update(run.direct.totals("direct", requests, reached))
    result.update(evidence.last.totals("last", requests, reached))
    result.update(evidence.history.totals("history", requests, reached))
    return result
