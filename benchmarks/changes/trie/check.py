"""Independent replay, exact call counts and indistinguishability witnesses."""
from copy import deepcopy
from functools import partial
from itertools import product

from candidate import run
from hybrid import run as hybrid


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def typed(rows):
    return [[(type(v), v) for v in row] for row in rows]


def direct(evaluate, initial, frames):
    state = dict(initial)
    for patch, ids in frames:
        # A None tombstone is observationally identical to an absent key.
        state.update(patch)
        yield [evaluate(r, state.get) for r in ids]


def indexed(evaluate, initial, frames):
    """Discard the one cached result as soon as a recorded value changes."""
    state, cache, users = dict(initial), {}, {}
    for patch, ids in frames:
        for key, new in patch.items():
            old = state.get(key)
            if type(old) is type(new) and old == new:
                continue
            state[key] = new
            for r in list(users.get(key, ())):
                reads, _ = cache.pop(r)
                for other in reads:
                    users[other].remove(r)
        answers = []
        for r in ids:
            if r not in cache:
                reads = set()

                def read(k):
                    reads.add(k)
                    return state.get(k)

                cache[r] = reads, evaluate(r, read)
                for k in reads:
                    users.setdefault(k, set()).add(r)
            answers.append(cache[r][1])
        yield answers


def recent(capacity, evaluate, initial, frames):
    """Keep the most recently used complete records per request."""
    state, history = dict(initial), {}
    for patch, ids in frames:
        state.update(patch)
        answers = []
        for r in ids:
            versions = history.setdefault(r, [])
            for i, (trace, answer) in enumerate(versions):
                if all(type(state.get(k)) is type(v) and state.get(k) == v
                       for k, v in trace.items()):
                    versions.pop(i)
                    break
            else:
                trace = {}

                def read(k):
                    trace[k] = state.get(k)
                    return trace[k]

                answer = evaluate(r, read)
            versions.insert(0, (trace, answer))
            del versions[capacity:]
            answers.append(answer)
        yield answers


def measure(method, evaluate, initial, frames):
    """Count actual calls and full evaluator traces outside the policy."""
    original = deepcopy((initial, frames))
    history = []
    consumed = 0

    def source():
        nonlocal consumed
        for frame in frames:
            consumed += 1
            yield frame

    def observed(request, read):
        trace = []

        def probe(key):
            result = read(key)
            trace.append((key, result))
            return result

        output = evaluate(request, probe)
        history.append((request, tuple(trace), output))
        return output

    iterator = iter(method(observed, initial, source()))
    require(consumed == 0, "premature frame consumption")
    answers = []
    for i in range(len(frames)):
        row = next(iterator)
        require(type(row) is list and consumed == i+1, "lookahead or invalid row")
        answers.append(row)
    sentinel = object()
    require(next(iterator, sentinel) is sentinel, "surplus result")
    require(len({id(row) for row in answers}) == len(answers), "shared list")
    require((initial, frames) == original, "mutated input")
    return typed(answers), history


def invoice(request, read):
    plan = read("plan")
    rate = read("rate/" + plan)
    units = read("units")
    cap = read("cap")
    return min(rate*units, cap)


def invoices():
    initial = {"plan": "home", "rate/home": 3, "rate/away": 7, "rate/guest": 11,
               "units": 2, "cap": 100}
    plans = ("home", "away", "guest")

    def cycle(n):
        return [({"plan": plans[i % n]}, ["quote"]) for i in range(128)]

    restored = [({}, ["quote"])]
    for _ in range(127):
        restored.extend([({"units": 3}, []), ({"units": 2}, ["quote"])])
    fresh = [({"units": 1000+i}, ["quote"]) for i in range(128)]
    methods = (direct, indexed, partial(recent, 1), partial(recent, 2), run)
    print("stream       direct indexed last two trie   (evaluator calls)")
    for name, frames, expected in (
        ("two plans", cycle(2), [128, 128, 128, 2, 2]),
        ("three plans", cycle(3), [128, 128, 128, 128, 3]),
        ("restored", restored, [128, 128, 1, 1, 1]),
        ("new units", fresh, [128, 128, 128, 128, 128]),
    ):
        reference = typed(direct(invoice, initial, iter(frames)))
        if name == "new units":
            require(all(row == [(int, 100)] for row in reference), "cap")
        counts = []
        for method in methods:
            outputs, history = measure(method, invoice, initial, frames)
            require(outputs == reference, name)
            require(all(len(trace) == 4 for _, trace, _ in history), "read count")
            counts.append(len(history))
        require(counts == expected, (name, counts))
        answers, history = measure(hybrid, invoice, initial, frames)
        require(answers == reference and len(history) == expected[-1], "hybrid")
        print(f"{name:12}", *counts)

    # Diagnostic only. Intercept explicit state.get calls on an otherwise
    # ordinary mapping. This counts neither hash work nor wall-clock time.
    class Meter(dict):
        def copy(self):
            return Meter(self)

        def get(self, key, default=None):
            nonlocal lookups
            lookups += 1
            return super().get(key, default)

    for name, frames, expected in (
        ("unchanged", [({}, ["quote"]) for _ in range(128)], [512, 4]),
        ("fresh", fresh, [893, 1021]),
    ):
        observed = []
        for method in (run, hybrid):
            lookups = 0
            results = list(method(invoice, Meter(initial), iter(frames)))
            require(results == list(direct(invoice, initial, iter(frames))), name)
            observed.append(lookups)
        require(observed == expected, name)
        print(f"state.get {name:10} trie {observed[0]}, hybrid {observed[1]}")


def dynamic(request, read):
    if request == "constant":
        return None
    if request == "":
        return read("")
    selector = read("mode")
    key = "base" if selector is None else "other"
    result = read(key)
    read("mode")
    if result is None:
        return False
    if request == "typed":
        return result
    if result == 0:
        return read("extra")
    return True


def consistent_evaluator(history, default):
    """A total black box agreeing with all supplied observations.

    Filter observed traces by their next answer. Unknown continuations
    return the chosen default, with no lookahead or external state.
    """
    def evaluate(request, read):
        possibilities = [(t, y) for r, t, y in history if r == request]
        step = 0
        while possibilities:
            trace, answer = possibilities[0]
            if step == len(trace):
                return answer
            key = trace[step][0]
            value = read(key)
            possibilities = [(t, y) for t, y in possibilities
                             if type(t[step][1]) is type(value) and t[step][1] == value]
            step += 1
        return default
    return evaluate


def exhaustive():
    initial = {}
    # Missing keys, a real zero, text and bytes with the same spelling.
    alphabet = (None, 0, "x", b"x")
    ids = ["route", "constant", "", "typed", "route"]
    snapshots = [dict(zip(("mode", "base", "other", "extra", ""), row))
                 for row in product(alphabet, repeat=5)]
    frames = [({}, []), ({"absent": None}, ids.copy())]
    frames += [(s, ids.copy()) for s in snapshots + snapshots[::-1]]
    reference, all_calls = measure(direct, dynamic, initial, frames)
    answers, learned = measure(run, dynamic, initial, frames)
    require(reference == answers, "typed replay")
    fast, activations = measure(hybrid, dynamic, initial, frames)
    require(fast == answers and activations == learned, "hybrid replay")
    distinct = {(r, t) for r, t, _ in all_calls}
    require(len(learned) == len(distinct) == len({(r, t) for r, t, _ in learned}),
            "one evaluation per observed transcript")
    require({(r, t) for r, t, _ in learned} == distinct, "coverage")
    # Learning one request can give no general information on another.
    again, second = measure(run, dynamic, initial, frames)
    require(again == answers and len(second) == len(learned), "cross-run state")
    print("exhaustive  ", len(all_calls), "direct calls,", len(learned), "distinct traces")

    # Compare the two consistent evaluators on every snapshot. Their outputs
    # must diverge exactly outside the union of observed read certificates.
    past = frames[::79]
    reference, history = measure(direct, dynamic, initial, past)
    left, right = [consistent_evaluator(tuple(history), default) for default in (-1, -2)]
    for fn in (left, right):
        answers, replay = measure(direct, fn, initial, past)
        require(answers == reference and replay == history, "inconsistent witness")
    covered = uncovered = 0
    for state in snapshots:
        for request in ("constant", "route", "typed", "", "new"):
            known = any(r == request and all(
                type(state.get(k)) is type(v) and state.get(k) == v for k, v in trace)
                for r, trace, _ in history)
            a, b = left(request, state.get), right(request, state.get)
            if known:
                covered += 1
                require(type(a) is type(b) and a == b, "broken certificate")
            else:
                uncovered += 1
                require((a, b) == (-1, -2), "no ambiguity")
    require(covered and uncovered, "witness coverage")
    print("witness     ", covered, "covered and", uncovered, "ambiguous request states")


if __name__ == "__main__":
    invoices()
    exhaustive()
    print("OK. Ordered outputs, forward consumption, optimal call counts and witnesses.")
