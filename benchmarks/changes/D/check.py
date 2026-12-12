"""Self-test the audit with small controls and deliberately faulty methods."""
from itertools import chain
import json

if __package__:
    from .probe import audit
else:
    from probe import audit


def _direct(evaluate, initial, frames):
    state = initial.copy()
    for delta, requests in frames:
        # For get(key) a None tombstone and absence are equivalent.
        state.update(delta)
        yield [evaluate(q, state.get) for q in requests]


def _first(evaluate, initial, frames):
    # Processing one frame at construction time is legal.
    stream = _direct(evaluate, initial, frames)
    item = next(stream, None)
    return iter(()) if item is None else chain([item], stream)


def _reorder(evaluate, initial, frames):
    state = initial.copy()
    for delta, requests in frames:
        state.update(delta)
        table = {q: evaluate(q, state.get) for q in reversed(requests)}
        if requests:
            evaluate(requests[0], state.get)
        yield [table[q] for q in requests]


def _reuse(bug=None):
    retained = {}

    def run(evaluate, initial, frames):
        state = initial.copy()
        memo = retained if bug == "persistent" else {}
        for delta, requests in frames:
            if requests or bug != "empty":
                state.update(delta)
            out = []
            for q in requests:
                prior = memo.get(q)
                if prior is None or any(state.get(k) != v for k, v in prior[1].items()):
                    deps = {}

                    def read(k):
                        value = state.get(k)
                        if bug != "absence" or value is not None:
                            deps[k] = value
                        return value

                    result = evaluate(q, read)
                    if prior and result == prior[0]:
                        if bug == "branch":
                            # Re-stamp the old dependencies and lose the new ones.
                            deps = {k: state.get(k) for k in prior[1]}
                        if bug == "type":
                            result = prior[0]
                    memo[q] = result, deps
                out.append(memo[q][0])
            yield out
    return run


def _broken(bug):
    previous = {}

    def run(evaluate, initial, frames):
        if bug == "guess" and initial:
            yield []
        state = initial.copy()
        shared = []
        last = None
        for i, (delta, requests) in enumerate(frames):
            if bug == "partial" and len(delta) > 1 and "balance" in requests:
                key = next(iter(delta))
                state[key] = delta[key]
                evaluate("balance", state.get)
            state.update(delta)
            if bug == "unsolicited" and not requests:
                evaluate("extra", state.get)
            if bug == "ignored" and "marker" in requests:
                evaluate("marker", lambda k: 123)
            if bug == "read-error" and "marker" in requests:
                try:
                    evaluate("marker", {}.__getitem__)
                except Exception:
                    pass
            if bug == "read-type" and "flag" in requests and state.get("x") == 0:
                evaluate("flag", lambda k: False if k == "x" else state.get(k))
            if bug == "repeat" and "twice" in requests:
                answers = iter([state.get("echo"), "wrong"])
                evaluate("twice", lambda k: next(answers))
            if bug == "temporary":
                old = initial.copy()
                initial.update(delta)
            out = [evaluate(q, state.get) for q in requests]
            if bug == "temporary":
                initial.clear()
                initial.update(old)
            if bug == "leak":
                for j, q in enumerate(requests):
                    out[j] = previous.setdefault((evaluate, q), out[j])
            if bug == "initial":
                initial["changed"] = 0
            if bug == "delta" and delta.get("x") == 0:
                delta["x"] = False
            if bug == "requests":
                requests.reverse()
            if bug == "alias" and not requests:
                out = requests
            if bug == "identity" and requests and requests == out:
                out = requests
            if bug == "reuse":
                shared[:] = out
                out = shared
            if bug == "shape":
                out = tuple(out)
            if bug == "order":
                out.reverse()
            if bug == "omit":
                out = list(dict.fromkeys(out))
            if bug == "dormant" and i > 2000 and "sleep" in requests:
                out[requests.index("sleep")] = 19
            if not i:
                first = out
            if bug == "cross":
                if not i and "out" in previous:
                    previous["out"].append(0)
                previous["out"] = out
            if bug == "middle" and i == 317:
                saved = out
            if bug == "middle" and i == 1000:
                saved.append(0)
            if bug == "middle" and i == 1001:
                saved.pop()
            if bug == "late" and i == 1000:
                first.append(0)
            if bug == "late" and i == 1001:
                first.pop()
            last = out
            yield out
        if bug == "after" and last is not None:
            last.append(None)
    return run


def _primed_edit(evaluate, initial, frames):
    # The caller can see this edit before asking for the first output.
    pair = next(frames, None)
    if pair is None:
        return iter(())
    pair[1].append("new")

    def stream():
        pair[1].pop()
        yield from _direct(evaluate, initial, chain([pair], frames))

    return stream()


def _caught(evaluate, initial, frames):
    try:
        data = list(frames)
    except AssertionError:
        return iter(())
    return _direct(evaluate, initial, data)


def _canaries():
    yield "eager", lambda f, i, s: _direct(f, i, list(s)), "read ahead"
    yield "caught", _caught, "read ahead"
    yield "primed", _primed_edit, "input changed on return"
    yield "missing", lambda f, i, s: iter(()), "missing frame"
    yield "extra", lambda f, i, s: chain(_direct(f, i, s), [[]]), "extra output"
    yield "iterable", lambda f, i, s: [], "not return an iterator"
    for bug in ("empty", "absence", "branch", "type", "persistent"):
        yield bug, _reuse(bug), "wrong or changed"
    for bug, reason in (
        ("guess", "before consuming"), ("partial", "incorrect current read"),
        ("ignored", "incorrect current read"), ("unsolicited", "outside current"),
        ("read-error", "failed read"), ("read-type", "incorrect current read"),
        ("repeat", "incorrect current read"),
        ("initial", "mutated initial"), ("temporary", "input changed"),
        ("delta", "mutated frame"), ("requests", "mutated frame"),
        ("alias", "fresh output"), ("reuse", "fresh output"),
        ("identity", "fresh output"),
        ("shape", "fresh output"),
    ):
        yield bug, _broken(bug), reason
    for bug in ("leak", "order", "omit", "dormant", "late", "middle", "after", "cross"):
        yield bug, _broken(bug), "wrong or changed"


def main():
    for control, calls, reads in (
        (_direct, 7197, 14179), (_first, 7197, 14179),
        (_reorder, 9094, 17349), (_reuse(), 5603, 11075),
    ):
        stats = audit(control)
        expected = {"ok": True, "streams": 10, "frames": 2091, "empty_requests": 194,
                    "requests": 7197, "evaluations": calls, "reads": reads}
        if json.loads(json.dumps(stats, allow_nan=False)) != expected:
            raise AssertionError(f"unexpected positive control counts {stats!r}")
    count = 0
    for label, bad, reason in _canaries():
        try:
            audit(bad)
        except AssertionError as error:
            if reason not in str(error):
                raise AssertionError(f"{label} failed for another reason") from error
        else:
            raise AssertionError(f"missed deliberate fault {label}")
        count += 1
    print(f"Passed four correct controls and rejected {count} deliberate faults.")


if __name__ == "__main__":
    main()
