"""Independent exhaustive and adversarial checks of the prefix/window rule."""
from collections import Counter
from itertools import product
from random import Random

from window import Trace, simulate, work


def require(ok, context):
    if not ok:
        raise AssertionError(context)


def lru(k, start, ids):
    # Derive the exact LRU stack afresh from the entire virtual history.
    past = list(start)
    misses, events = [], []
    for i, x in enumerate(ids):
        newest = list(dict.fromkeys(reversed(past)))[:k]
        if x not in newest:
            misses.append(i)
            if len(newest) == k:
                events.append((i, newest[-1]))
        past.append(x)
    end = tuple(reversed(list(dict.fromkeys(reversed(past)))[:k]))
    return Trace(tuple(misses), tuple(events), end)


def choices(residents, suffix):
    # Brute force every clipped pair. Delete residents in order of their
    # first appearances, stopping with one left. Among the unseen take oldest.
    options = {}
    for p in range(1, len(residents)+1):
        for h in range(len(suffix)+1):
            remaining = list(residents[:p])
            for x in suffix[:h]:
                if len(remaining) == 1:
                    break
                if x in remaining:
                    remaining.remove(x)
            # Decisions with the same victim lead to identical cache states.
            options[remaining[0]] = (p, h)
    return options


def paths(k, start, ids):
    """Enumerate all distinct trajectories under arbitrary adaptive choices."""
    def visit(i, resident, misses, events, rules):
        if i == len(ids):
            yield Trace(misses, events, resident), rules
            return
        x = ids[i]
        if x in resident:
            rest = tuple(y for y in resident if y != x)
            yield from visit(i+1, rest+(x,), misses, events, rules)
        elif len(resident) < k:
            yield from visit(i+1, resident+(x,), misses+(i,), events, rules)
        else:
            for y, rule in choices(resident, ids[i+1:]).items():
                rest = tuple(z for z in resident if z != y)
                yield from visit(i+1, rest+(x,), misses+(i,), events+((i, y),),
                                 {**rules, i: (resident, rule)})
    yield from visit(0, start, (), (), {})


def check_certificates(k, start, ids, trace):
    for i, victim in trace.evictions:
        before = start + ids[:i]
        past = before[::-1].index(victim)
        future = ids[i:]
        stop = future.index(victim) if victim in future else len(future)
        newer = set(before[len(before)-past:] + future[:stop])
        require(len(newer) >= k, ("missing witness", start, ids, trace, i))


def exhaustive():
    alphabet = "abcd"
    costs = dict(zip(alphabet, (0, 7, 91, 1000003)))
    retirement = dict(zip(alphabet, (43, 11, 29, 0)))
    streams = traces = improvements = 0
    for k in (1, 2, 3):
        for size in range(k+1):
            start = tuple(alphabet[:size])
            for length in range(6):
                for ids in product(alphabet, repeat=length):
                    streams += 1
                    baseline = lru(k, start, ids)
                    require(simulate(k, ids, initial=start, choose=(1, 0)) == baseline, "LRU")
                    direct_work = work(baseline, ids, costs, retire=retirement)
                    baseline_drops = Counter(x for _, x in baseline.evictions)
                    possible = set()
                    for expected, rules in paths(k, start, ids):
                        traces += 1

                        def choose(i, current, full):
                            resident, pair = rules[i]
                            require(resident == current and full == ids, "policy arguments")
                            return pair

                        got = simulate(k, ids, initial=start, choose=choose)
                        require(got == expected, ("wrong simulated trajectory", got, expected))
                        possible.add(got)
                        check_certificates(k, start, ids, got)
                        require(set(got.misses) <= set(baseline.misses), "extra miss")
                        require(got.end == baseline.end, "different endpoint")
                        drops = Counter(x for _, x in got.evictions)
                        require(all(v <= baseline_drops[x] for x, v in drops.items()), "retirements")
                        require(work(got, ids, costs, retire=retirement) <= direct_work, "charges")
                        improvements += len(got.misses) < len(baseline.misses)
                    one = simulate(k, ids, initial=start)
                    require(one in possible, "one-step policy")
                    saved = set(baseline.misses) - set(one.misses)
                    require(all(i-1 in one.misses for i in saved), "one-step pairs")
                    for h in range(k-1):
                        full = simulate(k, ids, initial=start, choose=(k, h))
                        clipped = simulate(k, ids, initial=start, choose=(h+1, h))
                        require(full == clipped, "prefix clipping")
    require(improvements > 0, "no strict improvement")
    print(f"{streams} frames, {traces} trajectories, {improvements} strictly fewer misses")


def journal():
    # Forecast and LRU independently retire dependencies before each frame.
    rng = Random(50291)
    labels = "abcdefg"
    costs = dict(zip(labels, (1, 3, 5, 7, 11, 13, 17)))
    left = right = ()
    deps = {x: {x} for x in labels}
    for _ in range(500):
        edited = set(rng.choices(labels, k=rng.randrange(4)))
        a = tuple(x for x in left if not deps[x] & edited)
        b = tuple(x for x in right if not deps[x] & edited)
        for x in labels:
            if x in edited:
                deps[x] = {x, rng.choice(labels)}
        ids = tuple(rng.choices(labels, k=rng.randrange(10)))

        def adaptive(i, current, full):
            return rng.randrange(1, 7), rng.randrange(11)

        old = lru(4, a, ids)
        new = simulate(4, ids, initial=b, choose=adaptive)
        left, right = old.end, new.end
        require(left == right and set(new.misses) <= set(old.misses), "frame boundary")
        require(work(new, ids, costs, retire=costs) <= work(old, ids, costs, retire=costs),
                "journal work")


def harmful_variants():
    # One full compulsory-admission step helper, with a chosen victim policy.
    def other(k, start, ids, victim):
        resident, drops, misses = list(start), [], []
        for i, x in enumerate(ids):
            if x in resident:
                resident.remove(x)
            else:
                misses.append(i)
                if len(resident) == k:
                    y = victim(resident, ids[i+1:])
                    drops.append((i, y))
                    resident.remove(y)
            resident.append(x)
        return Trace(tuple(misses), tuple(drops), tuple(resident))

    def farthest(resident, suffix):
        return max(resident, key=lambda x: suffix.index(x) if x in suffix else len(suffix))

    # Omitting an older resident leaves the selected victim unprotected.
    wrong = other(3, "abc", "dbc", lambda c, s: farthest(c[1:], s))
    require(wrong.misses == (0, 2) and lru(3, "abc", "dbc").misses == (0,), "non-prefix")

    # Ties toward newest silently damage the next frame.
    wrong = other(2, "ab", "c", lambda c, s: c[-1])
    right = lru(2, "ab", "c")
    require(wrong.end == ("a", "c") and right.end == ("b", "c"), "tie order")
    require(simulate(2, "b", initial=wrong.end).misses == (0,) and
            simulate(2, "b", initial=right.end).misses == (), "tie effect")

    # Looking only at the final request leaves a hole in the observed suffix.
    price = {"a": 1, "b": 1000000, "c": 1}
    wrong = other(2, "ab", "cba", lambda c, s: farthest(c, s[-1:]))
    right = lru(2, "ab", "cba")
    require(wrong.misses == (0, 1) and right.misses == (0, 2), "sampled future")
    require(work(wrong, "cba", price) == 1000001 and work(right, "cba", price) == 2,
            "harmful weighting")

    # Even two legal policies with identical miss counts need not cost the same.
    one = simulate(2, "cab", initial="ab")
    two = simulate(2, "cab", initial="ab", choose=lambda i, c, s: (1 if i == 0 else 2, 1))
    require(one.end == two.end == ("a", "b"), "weighted example endpoint")
    require(one.misses == (0, 2) and two.misses == (0, 1), "weighted example positions")
    require(work(one, "cab", price) == 1000001 and work(two, "cab", price) == 2,
            "weighted example costs")


if __name__ == "__main__":
    harmful_variants()
    journal()
    exhaustive()
    print("OK. Pointwise inclusion, endpoints, weighted charges and adversarial examples.")
