"""Exact checks for a key-probe model. Run with python3 -B check.py.

Only the choice between two routes is at issue. Each callback costs one
unit. Direct evaluation costs n. Grouping pays a known overhead H plus one
unit per distinct key. Regret is the cost above the cheaper route on this
same input. These are work units, never timings.
"""

from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from math import comb, isqrt, prod
import json


def require(condition, where):
    if not condition:
        raise AssertionError(where)


def patterns(n, prefix=(), kinds=0):
    """One representative of every equality pattern, in first-seen order."""
    if len(prefix) == n:
        yield prefix
    else:
        for i in range(kinds + 1):
            yield from patterns(n, prefix + (i,), max(kinds, i + 1))


def evaluate(keys, group):
    """A callback can return None. The index preserves the first representative."""
    calls, out, cache = [], [], {}

    def task(i):
        calls.append(i)
        k = keys[i]
        return None if k == 0 else (k, k * k)

    for i, k in enumerate(keys):
        if not group:
            out.append(task(i))
        else:
            if k not in cache:
                cache[k] = task(i)
            out.append(cache[k])
    return out, calls


def loss(n, k, overhead, group_probability):
    delta = k + overhead - n
    return group_probability * delta - min(0, delta)


def after_reads(n, observed, kinds, overhead):
    """Sharp direct and group regret caps, then a minimax grouping probability.

    Condition on the keys already read at 'observed' different positions.
    This guards against every completion. It does not exploit randomness
    in the choice of positions.
    """
    if not all(type(x) is int for x in (n, observed, kinds)):
        raise TypeError("position and key counts must be integers")
    if not (1 <= n and 0 <= observed <= n and 0 <= kinds <= observed
            and bool(kinds) == bool(observed) and 0 <= overhead <= n):
        raise ValueError("inconsistent counts or overhead")
    H = F(overhead)
    direct = max(F(0), n - max(1, kinds) - H)
    group = max(F(0), kinds - observed + H)
    return direct, group, direct/(direct+group) if direct+group else F(0)


def check_completions(completions):
    worst, mixed = {}, {}
    for (q, seen), counts in completions.items():
        require(counts == set(range(max(1, seen), seen+8-q+1)), "completion interval")
        d, g, p = after_reads(8, q, seen, 2)
        require(d == max(loss(8, k, 2, 0) for k in counts), "direct cap")
        require(g == max(loss(8, k, 2, 1) for k in counts), "group cap")
        require(d*(1-p) == g*p == max(loss(8, k, 2, p) for k in counts), "coin cap")
        worst[q] = max(worst.get(q, 0), min(d, g))
        mixed[q] = max(mixed.get(q, 0), g*p)
    require(worst[3] == 2 and mixed[3] == F(6, 5), "fixed positions")
    require(mixed[0] == F(10, 7) and mixed[8] == 0, "no reads or census")
    return mixed[3]


def choose_eight(read_key, triple, ticket):
    """Supply a uniform 3-subset of range(8) and an independent ticket in range(11)."""
    # The unconditional grouping branch never needs to read a key.
    return ticket < 4 or len({read_key(i) for i in triple}) < 3


def pair_plan(n, overhead, fee=0):
    """Return (blind grouping probability, pair test probability, loss bound).

    For a pair test, probe two uniform distinct positions and group on a match.
    Go direct with the remaining probability. The bound includes the extra
    probe fee, with a fallback to the best blind coin for small batches.
    The plan is asymptotically optimal to additive O(1) at fixed overhead
    fraction and fixed probe price. It need not be optimal for finite n.
    """
    H, fee = F(overhead), F(fee)
    if type(n) is not int or n < 2 or not 0 <= H <= n or fee < 0:
        raise ValueError("need integer n >= 2, 0 <= overhead <= n, fee >= 0")
    if H == 0 or H >= n - 1:
        return F(H == 0), F(0), F(0)
    h, a = H/n, n-H
    blind = (a-1)/(n-1)
    fallback = (blind, F(0), H*blind)
    limit = min(h, 4*(1-h)/h**2)
    shift = isqrt(int(4*h*limit*a))
    t = 1 - h - F(shift, n)
    if t <= 0:
        return fallback
    test = min(h, 4*t*n*(n-1)/(H+1)**2)
    gap = shift - isqrt(int(4*h*test*a)) + 2*test
    bound = H*t + max(0, gap) + 2*fee*test
    return (t, test, bound) if bound < H*blind else fallback


def pair_extrema(n, k):
    """Exact min and max match probabilities, given n positions and k keys."""
    size, extra = divmod(n, k)
    low = size * ((size-1)*k + 2*extra)
    high = (n-k) * (n-k+1)
    return F(low, n*(n-1)), F(high, n*(n-1))


def check_pairs(histograms):
    """Certify the paid eight-job game and finite bounds for the pair plan."""
    matches = {k: [] for k in range(1, 9)}
    paid = 0
    for shape, keys in histograms.items():
        k = len(shape)
        p = F(sum(x == y for x, y in combinations(keys, 2)), 28)
        matches[k].append(p)
        # 40 blind grouping tickets, 16 direct and 7 pair tests. Two reads
        # cost one unit. This policy is for this specific game and fee.
        paid = max(paid, loss(8, k, 2, (40+7*p)/63) + F(7, 63))
    for k, probs in matches.items():
        require((min(probs), max(probs)) == pair_extrema(8, k), "pair extrema")
    # Uniformly relabel and shuffle eight singles, one class, or two fours.
    unique, same, balanced = F(29, 42), F(6, 42), F(7, 42)
    mismatch = balanced * (1 - min(matches[2]))
    posterior_loss = 4 * mismatch / (unique + mismatch)
    require(posterior_loss == F(16, 33) < F(1, 2), "stop after mismatch")
    require(2*unique == 5*same+4*balanced == 1+4*mismatch == paid == F(29, 21),
            "paid minimax")

    checked = 0
    for n in (2, 3, 5, 8, 16, 81, 256, 1024):
        for h in (F(1, 8), F(1, 2), F(17, 20), F(9, 10)):
            H = h*n
            for fee in (0, F(1, 2)):
                t, test, bound = pair_plan(n, H, fee)
                require(0 <= t <= t+test <= 1, "pair probabilities")
                require(bound <= max(0, H*(n-1-H)/(n-1)), "blind fallback")
                for k in range(1, n+1):
                    low, high = pair_extrema(n, k)
                    p = high if k+H > n else low
                    risk = loss(n, k, H, t+test*p) + 2*fee*test
                    require(risk <= bound, "pair certificate")
                    checked += 1
    t, test, bound = pair_plan(10**6, 500000)
    require((t, test, bound) == (F(499293, 10**6), F(1, 2), F(499295, 2)),
            "large pair certificate")
    return {"pair_risks_checked": checked, "paid_half_minimax": str(paid),
            "million_pair_upper": str(bound)}


def small_game():
    """Exhaust the 8-row game with 3 probes and overhead 2."""
    triples = list(combinations(range(8), 3))
    worst = Counter()
    by_k = Counter()
    histograms = {}
    completions = {}
    count = 0
    for sample in patterns(3):
        reads = []

        def key(i):
            reads.append(i)
            return sample[i]

        group_votes = sum(choose_eight(key, range(3), j) for j in range(11))
        require(group_votes == (4 if len(set(sample)) == 3 else 11), "coin rule")
        require(reads == list(range(3)) * 7, "coin-first read count")
    for keys in patterns(8):
        count += 1
        out, calls = evaluate(keys, False)
        cached, first = evaluate(keys, True)
        require(out == cached and calls == list(range(8)), "direct vs grouped")
        require(first == [keys.index(k) for k in dict.fromkeys(keys)], "representatives")
        shape = tuple(sorted(Counter(keys).values()))
        histograms[shape] = keys
        k = len(shape)
        for q in range(9):
            completions.setdefault((q, len(set(keys[:q]))), set()).add(k)
        misses = sum(len({keys[i], keys[j], keys[l]}) == 3 for i, j, l in triples)
        miss = F(misses, len(triples))
        probabilities = {
            "direct": 0,
            "grouped": 1,
            "no_probe_coin": F(5, 7),
            "fixed_hit": int(len(set(keys[:3])) < 3),
            "uniform_hit": 1 - miss,
            "uniform_coin": 1 - F(7, 11) * miss,
        }
        for label, p in probabilities.items():
            worst[label] = max(worst[label], loss(8, k, 2, p))
        by_k[k] = max(by_k[k], loss(8, k, 2, probabilities["uniform_coin"]))
        if shape == (2, 2, 2, 2):
            require(miss == F(4, 7), "four hidden pairs")

    require(count == 4140 and len(histograms) == 22, "partition counts")
    worst["fixed_coin"] = check_completions(completions)
    miss = F(comb(4, 3) * 2**3, comb(8, 3))
    coin = miss / (1 + miss)
    require(2 * coin == 2 * miss * (1 - coin) == F(8, 11), "equalized loss")
    require(worst == {"direct": 5, "grouped": 2, "no_probe_coin": F(10, 7), "fixed_hit": 3,
                      "fixed_coin": F(6, 5),
                      "uniform_hit": F(8, 7), "uniform_coin": 2 * coin}, "minimax certificate")
    saved = worst["no_probe_coin"] - worst["uniform_coin"]
    paid_reads = 3 * (1-coin)
    require(saved / 3 == F(18, 77) and saved / paid_reads == F(18, 49), "probe prices")
    return histograms, {
        "patterns": count, "pattern_subset_pairs": count * len(triples),
        "completion_intervals": len(completions),
        "coin_first_expected_reads": str(paid_reads),
        "coin_first_break_even_fee": str(saved / paid_reads),
        "worst_regret": {label: str(r) for label, r in worst.items()},
        "coin_worst_by_class_count": {k: str(by_k[k]) for k in range(1, 9)},
    }


def weights(p, degree):
    """Exact coefficients of the smoothed distinct-count estimate.

    For sampled frequency j the contribution is
    1 - (-u/p)^j Pr(Bin(degree, 1-u^2) >= j), where u=1-p.
    Expand the tail first to avoid subtracting nearly equal probabilities.
    Unseen classes contribute 0, counts beyond the table contribute 1.
    """
    u = 1 - p
    return tuple(1 - (-1)**j * sum(
        comb(degree, i) * u**(j + 2 * (degree - i)) * p**(i - j) * (1 + u)**i
        for i in range(j, degree + 1)) for j in range(degree + 1))


def estimate(counts, table):
    return sum((table[j] if j < len(table) else 1 for j in counts), F(0))


def miss_counts(sizes):
    """Entry q counts q-subsets of positions with no repeated key."""
    coeff = [1]
    for size in sizes:
        coeff.append(0)
        for j in range(len(coeff) - 1, 0, -1):
            coeff[j] += size * coeff[j-1]
    return coeff


def choose_group(n, budget, overhead, read_key, randbelow):
    """Return (use_grouping, keys_read) before any callback evaluation.

    Supply a total read_key(i) giving stable dictionary keys and independent
    uniform randbelow(bound). Float overheads retain their exact binary value.
    The exact reference implementation draws one coin per position. It
    bounds key reads, not loop iterations. Include all overhead in real use.
    """
    if type(n) is not int or type(budget) is not int:
        raise TypeError("n and budget must be integers")
    if not 0 <= budget <= n or not 0 <= overhead <= n:
        raise ValueError("need 0 <= budget, overhead <= n")
    overhead = F(overhead)
    if not budget:
        return False, 0
    if budget == n:
        distinct = len({read_key(i) for i in range(n)})
        return distinct + overhead <= n, n
    selected = []
    for i in range(n):
        if randbelow(2 * n) < budget:
            if len(selected) == budget:
                return False, 0
            selected.append(i)
    degree = 0
    while 9**(degree + 1) <= n:
        degree += 1
    table = weights(F(budget, 2 * n), degree)
    frequencies = Counter([read_key(i) for i in selected])
    return estimate(frequencies.values(), table) + overhead <= n, len(selected)


def deficits(p, degree, size):
    """Coefficients of the signed bias series, via the energy recurrence."""
    u = 1 - p
    coeff = [u**i for i in range(size)]
    for _ in range(degree):
        state, result = 0, []
        for x in coeff:
            new = x + u * state
            y = u * new - state
            require(y*y + (1-u*u)*new*new == x*x + (1-u*u)*state*state, "energy")
            result.append(y)
            state = new
        coeff = result
    return [u**(degree + 1) * c for c in coeff]


def check_smoothing(histograms):
    """Enumerate all position subsets. Use exact probabilities, no simulation."""
    n, overhead = 8, 2
    spectra = {}
    for shape, keys in histograms.items():
        frequencies = Counter()
        for length in range(n + 1):
            for subset in combinations(range(n), length):
                counts = Counter(keys[i] for i in subset)
                frequencies[tuple(sorted(counts.values()))] += 1
        require(sum(frequencies.values()) == 2**n, "coverage")
        coeff = miss_counts(shape)
        k = len(shape)
        for q in range(n + 1):
            misses = frequencies[(1,) * q]
            require(misses == (coeff[q] if q <= k else 0), "no-match count")
            require(misses <= comb(k, q) * F(n, k)**q, "balanced upper bound")
        spectra[shape] = frequencies

    tested = 0
    for q in range(1, n + 1):
        p = F(q, 2*n)
        u = 1 - p
        chance = [p**j * u**(n-j) for j in range(n + 1)]
        for level in (0, 1, 2, 4):
            table = weights(p, level)
            bias = deficits(p, level, n)
            bound = n * u**(level + 1)
            variance = n * p * (1 + (u * (1 + 2*u))**level)**2
            for shape, frequencies in spectra.items():
                k = len(shape)
                mean = second = total = risk = F(0)
                for freq, multiplicity in frequencies.items():
                    size = sum(freq)
                    prob = multiplicity * chance[size]
                    point = estimate(freq, table)
                    total += prob
                    mean += prob * point
                    second += prob * point**2
                    group = size <= q and point + overhead <= n
                    risk += prob * loss(n, k, overhead, group)
                require(total == 1 and k - mean == sum(bias[s-1] for s in shape), "bias")
                require(abs(k - mean) <= bound and second - mean**2 <= variance, "moments")
                gap = abs(k + overhead - n)
                if gap > bound:
                    require(risk <= gap * (variance / (gap - bound)**2 + 2*u/q), "tail")
                require(max(0, risk - bound - n*2*u/q)**2 <= variance, "regret")
                tested += 1
    return tested


def one_pair_miss(n, q):
    """A uniform q-subset reveals a unique pair only if both positions occur."""
    return 1 - F(comb(q, 2), comb(n, 2))


def prefix_examples():
    """Read 64 distinct keys, then sample the tail without replacement."""
    # Each of eight blocks hides 448 copies of the first key before 64
    # fresh keys. The designated end-of-block probes miss every repeat.
    keys = list(range(64))
    prefix = set(keys)
    designated = prefix.copy()
    for i in range(8):
        keys.extend([0] * 448)
        keys.extend(range(64*(i+1), 64*(i+2)))
        designated.update(keys[-64:])
    n, k = len(keys), len(set(keys))
    require(n == 4160 and k == len(designated) == 576, "hidden copies")
    fresh = sum(key not in prefix for key in keys[64:])
    require(fresh == k - len(prefix), "all fresh tail keys are unique")
    miss = F(comb(fresh, 3), comb(n-64, 3))
    calls = k + (n-k)*miss
    require(miss == F(1241, 638664) < F(1, 512) and calls < 583, "heavy key")
    # In the other tail both copies of a single pair must be selected.
    pair = one_pair_miss(513, 3)
    dense = one_pair_miss(513, 512)
    require(pair == F(43775, 43776) and dense == F(2, 513), "rare pair")
    return {"heavy_key_miss_after_prefix": str(miss),
            "heavy_key_expected_calls": str(calls),
            "one_pair_miss_3_of_513": str(pair),
            "one_pair_miss_512_of_513": str(dense)}


def check_budget():
    """Drive the executable selector through every inclusion mask at n=9."""
    keys = (3, 3, 1, 2, 2, 0, 4, 4, 5)
    n, q, overhead = len(keys), 4, 3
    table = weights(F(q, 2*n), 1)
    for mask in range(1 << n):
        chosen = [i for i in range(n) if mask >> i & 1]
        draws = iter(q-1 if mask >> i & 1 else q for i in range(n))
        read = []

        def randbelow(bound):
            require(bound == 2*n, "coin denominator")
            return next(draws)

        def key(i):
            read.append(i)
            return keys[i]

        route, count = choose_group(n, q, overhead, key, randbelow)
        expected = Counter(keys[i] for i in chosen)
        require(read == (chosen if len(chosen) <= q else []), "probe order or cap")
        require(count == len(read) <= q, "read count")
        require(route == (len(chosen) <= q and
                          estimate(expected.values(), table) + overhead <= n), "route")
    require(choose_group(n, 0, 1, keys.__getitem__, None) == (False, 0), "no probes")
    require(choose_group(n, n, 3, keys.__getitem__, None) == (True, n), "census tie")
    fee = 1.0 + 2**-52
    require(choose_group(2, 2, fee, lambda i: 0, None) == (False, 2), "census rounding")
    draws = iter((0, 1))
    require(choose_group(2, 1, fee, lambda i: 0, randbelow=lambda _: next(draws)) ==
            (False, 1), "estimate rounding")
    return 1 << n


def witness(level):
    """Signed interpolation weights used in the lower bound."""
    nodes = [1, 2] + [16*j*j for j in range(1, level + 1)]
    w = {0: F(1)}
    for x in nodes:
        w[x] = -prod(F(y, y-x) for y in nodes if y != x)
    return w


def check_witnesses():
    checks = 0
    for level in range(1, 9):
        w = witness(level)
        mass = sum(v for v in w.values() if v > 0)
        mean = sum(x*v for x, v in w.items() if v > 0) / mass
        require(1 <= mass <= 3 and 1 <= mean <= 4, "normalization")
        for j in range(level + 2):
            require(sum(v * x**j for x, v in w.items()) == 0, "moment cancellation")

        # Any particular string of proposal acceptances has this likelihood.
        m = max(w)
        for visits in range(level + 1):
            for yes in range(visits + 1):
                diff = sum(v*x**yes*(m-x)**(visits-yes) for x, v in w.items())
                require(diff == 0, "transcript probability")
                checks += 1

        # Independently convolve exponential waiting times in coefficient form.
        cdf = {0: F(1)}
        for rate in sorted(w)[1:]:
            cdf = {x: v * F(rate, rate-x) for x, v in cdf.items()}
            cdf[rate] = -sum(cdf.values())
        require(cdf == w, "exponential coefficients")
        require(0 < sum(v / 2**x for x, v in w.items()) < 1, "gap at log 2")
    return checks


def main():
    histograms, result = small_game()
    result.update(check_pairs(histograms))
    result.update(smoothed_distributions=check_smoothing(histograms),
                  selector_masks=check_budget(), likelihood_checks=check_witnesses())
    result["no_match_profiles_and_sizes"] = 9 * len(histograms)
    result.update(prefix_examples())
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
