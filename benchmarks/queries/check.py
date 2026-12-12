"""Exhaust short quote streams and independently check prefix costs and failures."""

import argparse
from itertools import product
import json
from random import Random

from examples import range_sums
from speedups import AdaptiveQuery, QueryCosts


def require(test, reason):
    if not test:
        raise AssertionError(reason)


def rejects(error, operation):
    try:
        operation()
    except error:
        return
    raise AssertionError(f"Expected {error.__name__}")


def replay(setup, stream):
    """Observe the callbacks, and compare with a two-state offline dynamic program."""
    calls = []
    state = object()

    def build():
        calls.append("build")
        return state

    def direct(pair):
        calls.append("direct")
        return pair

    def prepared(s, pair):
        require(s is state, "Prepared state replaced unexpectedly")
        calls.append("ready")
        return pair

    runner = AdaptiveQuery(direct, build, prepared, build_cost=setup, quote=lambda pair: pair)
    offline_no, offline_yes = 0, setup
    paid = ready_count = 0
    eager = setup
    built_at = None
    require(runner.costs == QueryCosts(0, 0, None, 0, setup, 0, 0), "Empty stream")
    actions = []
    for step, (d, p) in enumerate(stream, 1):
        calls.clear()
        require(runner.query((d, p)) == (d, p), "Incorrect answer")
        if calls == ["build", "ready"]:
            require(built_at is None, "Built twice")
            built_at = step
            paid += setup
        elif calls == ["ready"]:
            require(built_at is not None, "Used state before construction")
        elif calls != ["direct"]:
            raise AssertionError(f"Unexpected callback sequence {calls}")
        ready = calls[-1] == "ready"
        actions.append(ready)
        paid += p if ready else d
        ready_count += int(ready)
        eager += p
        # The caller with foresight can build on any request and then use
        # either route. The alternative state is still able to build later.
        offline_yes = min(offline_yes + d, offline_yes + p, offline_no + setup + p)
        offline_no += d
        optimum = min(offline_no, offline_yes)
        actual = runner.costs
        require(actual == QueryCosts(step, ready_count, built_at, offline_no, eager,
                                     optimum, paid), "Incorrect accounting")
        require(optimum <= paid, "A plan beat the offline minimum")
        if setup == 0:
            require(paid == optimum, "Zero setup failed to match optimum")
        else:
            require(paid * setup <= (2 * setup - 1) * optimum, "Ratio exceeded")
            require(paid <= optimum + setup - 1, "Regret exceeded")
    return runner.costs, actions


def exhaustive(quick):
    rates = [(0, 0), (0, 3), (1, 0), (2, 1), (1, 1), (3, 0), (9, 2)]
    length = 3 if quick else 5
    streams = 0
    for setup in (0, 1, 2, 4, 7, 11):
        for stream in product(rates, repeat=length):
            replay(setup, stream)
            streams += 1
    return streams, streams * length


def limits():
    for setup in range(1, 129):
        cost, _ = replay(setup, [(1, 0)] * setup)
        require(cost.built_at == setup, "Late or early construction")
        require(cost.online == 2 * setup - 1 and cost.optimum == setup, "Tight case")
    huge = 1 << 4096
    cost, actions = replay(huge, [(huge - 1, 0), (1, 0), (5, huge), (9, 0), (0, 0)])
    require(actions == [False, True, False, True, False], "Huge quote precision or route")
    require(cost.online == 2 * huge + 4, "Wide integer arithmetic")
    cost, actions = replay(100, [(105, 3)])
    require(cost.online == 103 and actions == [True], "Single large saving")
    # Misestimate the prepared route on the only request. Setup is exact.
    _, actions = replay(1, [(1, 0)])
    require(actions == [True], "Expected adversarial first action")
    actual_setup, actual_direct, actual_ready = 1, 1, 10**6
    actual_chooser = actual_setup + actual_ready if actions[0] else actual_direct
    actual_best = min(actual_direct, actual_setup + actual_ready)
    require(actual_chooser > 2 * actual_best, "Bad estimates should break the exact guarantee")
    return actual_chooser // actual_best


def noisy_trials(trials):
    rng = Random(7178)
    for trial in range(trials):
        b = rng.randrange(100)
        stream = [(rng.randrange(40), rng.randrange(40)) for _ in range(rng.randrange(1, 35))]
        summary, actions = replay(b, stream)

        def actual(value):
            if trial % 2:
                return rng.randrange((value + 1) // 2, 2 * value + 1)
            return rng.randrange(150)

        setup = actual(b)
        real = [(actual(d), actual(p)) for d, p in stream]
        error = abs(setup - b) + sum(max(abs(d - u), abs(p - v))
                                    for (d, p), (u, v) in zip(stream, real))
        pay = (setup if summary.built_at is not None else 0)
        pay += sum(p if selected else d for selected, (d, p) in zip(actions, real))
        optimum = min(sum(d for d, _ in real), setup + sum(min(d, p) for d, p in real))
        require(pay <= 2 * optimum + 3 * error, "Additive quote bound")
        if trial % 2:
            require(pay <= 8 * optimum, "Multiplicative quote bound")


def contracts():
    def identity(x):
        return x

    for bad in (-1, True, 1.0, None, "2"):
        rejects(ValueError, lambda: AdaptiveQuery(identity, lambda: None, identity,
                                                  build_cost=bad, quote=identity))
        pool = AdaptiveQuery(identity, lambda: None, lambda _, q: q, build_cost=3, quote=identity)
        initial = pool.costs
        for pair in ((bad, 0), (2, bad)):
            rejects(ValueError, lambda: pool.query(pair))
            require(pool.costs == initial, "Invalid quote changed costs")

    log = []

    def build():
        log.append("build")
        if len(log) == 1:
            raise RuntimeError("fail once")
        return None

    def prepared(state, q):
        require(state is None, "None is a valid prepared state")
        if q == "fail":
            raise LookupError
        return q

    def direct(q):
        if q == "bad":
            raise KeyError
        if q == "recursive":
            return engine.query(q)
        if q == "reset":
            engine.reset()
        return q

    def quote(q):
        return (3, 0) if q in ("ready", "fail") else (0, 3)

    engine = AdaptiveQuery(direct, build, prepared, build_cost=3, quote=quote)
    initial = engine.costs
    rejects(KeyError, lambda: engine.query("bad"))
    rejects(RuntimeError, lambda: engine.query("recursive"))
    rejects(RuntimeError, lambda: engine.query("reset"))
    rejects(RuntimeError, lambda: engine.query("ready"))
    rejects(LookupError, lambda: engine.query("fail"))
    require(engine.costs == initial, "Failed requests advanced the successful prefix")
    require(engine.query("ready") == "ready" and len(log) == 3, "Construction retry")
    previous = engine.costs
    rejects(LookupError, lambda: engine.query("fail"))
    require(engine.costs == previous, "Failed prepared query changed accounting")
    require(engine.query("ready") == "ready" and len(log) == 3, "Lost successful state")
    engine.reset()
    require(engine.costs == initial, "Reset failed")
    engine.query("ready")
    require(len(log) == 4, "Reset reused old state")


def sums():
    rng = Random(931)
    count = 0
    for n in (0, 1, 2, 13, 65, 511):
        data = [rng.getrandbits(175) - (1 << 174) for _ in range(n)]
        snapshot = tuple(data)
        query = range_sums(data)
        data.clear()
        for _ in range(250):
            i, j = sorted(rng.choices(range(n + 1), k=2))
            require(query.query((i, j)) == sum(snapshot[i:j]), "Incorrect prefix sum")
            count += 1
        rejects(ValueError, lambda: query.query((-1, n)))
        rejects(ValueError, lambda: query.query((n + 1, n)))
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    contracts()
    streams, prefixes = exhaustive(args.quick)
    trials = 80 if args.quick else 1500
    noisy_trials(trials)
    report = dict(ok=True, streams=streams, checked_prefixes=prefixes,
                  imperfect_quotes=trials, tight_cases=128, range_sums=sums(),
                  unbounded_example_ratio=limits())
    print(json.dumps(report, sort_keys=True) if args.json else report)


if __name__ == "__main__":
    main()
