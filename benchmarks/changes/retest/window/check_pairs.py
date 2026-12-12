"""Cross-check the weighted path calculation by full policy enumeration."""
from fractions import Fraction as F
from itertools import product

from pairs import optimize
from window import Trace, simulate


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def policies(k, ids, initial):
    # Execute the cache directly. No LRU eligibility list or DP recurrence
    # is used in this oracle. Branch only where the permitted actions differ.
    def visit(i, current, misses, evictions, chosen):
        if i == len(ids):
            yield chosen, Trace(misses, evictions, current)
            return
        x = ids[i]
        if x in current:
            cache = tuple(z for z in current if z != x) + (x,)
            yield from visit(i+1, cache, misses, evictions, chosen)
        elif len(current) < k:
            yield from visit(i+1, current+(x,), misses+(i,), evictions, chosen)
        else:
            options = [0]
            if k > 1 and i+1 < len(ids) and ids[i+1] == current[0]:
                options.append(1)
            for slot in options:
                cache = current[:slot] + current[slot+1:] + (x,)
                dropped = evictions + ((i, current[slot]),)
                yield from visit(i+1, cache, misses+(i,), dropped,
                                 chosen + ((i,) if slot else ()))
    yield from visit(0, tuple(initial), (), (), ())


def unrestricted(k, ids, initial, costs):
    """Minimum evaluation charge over all compulsory-admission victims."""
    states = {frozenset(initial): 0}
    for x in ids:
        following = {}
        for cache, paid in states.items():
            if x in cache:
                choices = [cache]
            else:
                paid += costs[x]
                choices = [cache | {x}] if len(cache) < k else [
                    (cache - {y}) | {x} for y in cache]
            for after in choices:
                following[after] = min(paid, following.get(after, paid))
        states = following
    return min(states.values())


def bill(trace, ids, costs, retire):
    return (sum(costs[ids[i]] for i in trace.misses)
            + sum(retire[x] for _, x in trace.evictions))


def exhaustive():
    alphabet = "abcd"
    unit = dict.fromkeys(alphabet, 1)
    costs = dict(zip(alphabet, (1, 700, 0, 11)))
    retire = dict(zip(alphabet, (61, 0, 19, 3)))
    count = trajectories = 0
    for k in (1, 2, 3):
        for warm in range(k+1):
            initial = tuple(alphabet[:warm])
            for length in range(6):
                for ids in product(alphabet, repeat=length):
                    choices = dict(policies(k, ids, initial))
                    trajectories += len(choices)
                    count += 1
                    plan = optimize(k, ids, costs, initial=initial, retire=retire)
                    require(plan.baseline == choices[()], "baseline")
                    require(plan.trace == choices[plan.starts], "reconstructed trace")
                    charges = {s: bill(t, ids, costs, retire) for s, t in choices.items()}
                    require(charges[plan.starts] == min(charges.values()), "weighted minimum")
                    require(plan.saved == charges[()] - charges[plan.starts], "weighted saving")
                    selected = set(plan.starts)
                    replay = simulate(k, ids, initial=initial,
                                      choose=lambda i, c, r: (2, 1) if i in selected else (1, 0))
                    require(replay == plan.trace, "schedule replay")

                    equal = optimize(k, ids, initial=initial)
                    greedy = simulate(k, ids, initial=initial)
                    optimum = min(len(t.misses) for t in choices.values())
                    require(len(greedy.misses) == len(equal.trace.misses) == optimum, "unit costs")
                    require(equal.saved == len(equal.starts) == len(choices[()].misses)-optimum,
                            "unit saving")
                    any_rule = unrestricted(k, ids, initial, unit)
                    require(any_rule <= optimum <= k*any_rule, "unrestricted bound")
    print(f"{count} frames, {trajectories} pair-policy trajectories")


def examples():
    # Equal miss counts, different charges. The sharper decision depends
    # on which of the two neighboring pairs saves more.
    ids = "cab"
    charges = {"a": F(1, 3), "b": F(2, 3), "c": 1}
    plan = optimize(2, ids, charges, initial="ab")
    require(plan.starts == (1,) and plan.saved == F(2, 3), "choose later")
    plan = optimize(2, ids, charges, initial="ab", retire={"a": 5, "b": 0, "c": 0})
    require(plan.starts == (0,) and plan.saved == F(16, 3), "eviction price")
    plan = optimize(2, ids, dict.fromkeys(ids, 0), initial="ab")
    require(plan.saved == 0 and not plan.starts, "zero prices")

    for k in range(1, 9):
        initial = tuple(map(str, range(k)))
        word = tuple(x for x in ("new", *initial[:-1]) for _ in range(2))
        plan = optimize(k, word, initial=initial)
        ones = dict.fromkeys((*initial, "new"), 1)
        require(len(plan.trace.misses) == k, "no locally available pair")
        require(unrestricted(k, word, initial, ones) == 1, "attain factor K")

    prices = {"a": 1000000, "b": 1, "c": 1}
    word = "ccaa"
    plan = optimize(2, word, prices, initial="ab")
    require(bill(plan.trace, word, prices, dict.fromkeys(prices, 0)) == 1000001, "weighted gap")
    require(unrestricted(2, word, "ab", prices) == 1, "weighted unrestricted")


if __name__ == "__main__":
    examples()
    exhaustive()
    print("OK. Exact charges, schedule replay, equal weights and unrestricted comparisons.")
