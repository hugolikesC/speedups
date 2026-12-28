"""One-pass predicate orderings and deterministic image-strip checks."""

from collections import Counter
from random import Random


def predict(rows, checks, key, slots, *, horizon=4, q=8, stats=None):
    """Stable AND filter. Use equal-cost checks, 0 <= key(x) < slots and q >= 1."""
    if not checks:
        return list(rows)
    m = len(checks)
    guess = [0] * slots
    history = [-1] * (slots * horizon)
    heads = [0] * slots if horizon else None
    credit = 0
    result = []
    if stats is not None:
        stats["init"] += slots * (1 + horizon + bool(horizon))
    for x in rows:
        k = key(x)
        p = guess[k] if credit == q else 0
        if stats is not None:
            stats["keys"] += 1
            stats["reads"] += credit == q
            stats["budget"] += 1
            stats["probes"] += p != 0
        if p and not checks[p](x):
            j = p
            # Direct work is at least one and the credit is already full.
        else:
            # If p is zero there was no probe, so include check zero.
            for j, test in enumerate(checks):
                if j and j == p:
                    continue
                if not test(x):
                    break
            else:
                result.append(x)
                credit = min(q, credit + m)
                if stats is not None:
                    stats["scan"] += m
                continue
            credit = min(q, credit + j + 1 - q * (p > j))
            if stats is not None:
                stats["scan"] += j + 1
        candidate = j
        if horizon:
            # Find what followed the most recent occurrence of j for this key.
            head, start = heads[k], k * horizon
            successor, latest = j, -1
            for d in range(1, horizon + 1):
                prev = history[start + (head - d) % horizon]
                if prev < 0:
                    break
                if d == 1:
                    latest = prev
                if prev == j:
                    candidate = successor
                    break
                successor = prev
            if prev != j and latest >= 0:
                candidate = (2 * j - latest) % m
                if stats is not None:
                    stats["steps"] += 1
            history[start + head] = j
            heads[k] = (head + 1) % horizon
            if stats is not None:
                stats["reads"] += 1 + d
                stats["writes"] += 2
        guess[k] = candidate
        if stats is not None:
            stats["writes"] += 1
    return result


def move_front(rows, checks, key, slots, stats):
    """Each key has a complete linked permutation. Index m is the head cell."""
    m = len(checks)
    links = [list(range(1, m + 1)) for _ in range(slots)]
    for link in links:
        link.append(0)
    stats["init"] += slots * (m + 2)
    result = []
    for x in rows:
        link = links[key(x)]
        first = link[m]
        stats["keys"] += 1
        stats["reads"] += 2
        prev, j = m, first
        while j != m and checks[j](x):
            prev, j = j, link[j]
            stats["reads"] += 1
        if j == m:
            result.append(x)
        elif prev != m:
            link[prev], link[j], link[m] = link[j], first, j
            stats["reads"] += 1
            stats["writes"] += 3
    return result


def two(rows, checks, stats):
    """Original global two-slot policy specialized to unit weights and q=8."""
    result = []
    hints = ()
    credit = 0
    for x in rows:
        stats["budget"] += 1
        if not checks[0](x):
            credit = min(16, credit + 1)
            continue
        tried = hints[:credit // 8]
        stats["reads"] += len(tried)
        for r, j in enumerate(tried, 1):
            stats["probes"] += 1
            if not checks[j](x):
                credit = min(16, credit + 2 - 8 * (r - 1))
                break
        else:
            for i in range(1, len(checks)):
                if i not in tried and not checks[i](x):
                    if i > 1:
                        for h in hints:
                            stats["reads"] += 1
                            if h == i:
                                break
                        else:
                            stats["reads"] += bool(hints)
                            hints = (i,) + hints[:1]
                            stats["writes"] += len(hints)
                    break
            else:
                result.append(x)
                i = len(checks) - 1
            stats["scan"] += i
            credit = min(16, credit + i + 1 - 8 * sum(j > i for j in tried))
    return result


def direct(rows, checks):
    out = []
    for x in rows:
        for f in checks:
            if not f(x):
                break
        else:
            out.append(x)
    return out


def tiles(seed, family, m=64, slots=8):
    rng = Random(seed)
    pos = [rng.randrange(m) for _ in range(slots)]
    speeds = (-3, -2, -1, 1, 2, 3)
    velocity = [rng.choice(speeds) for _ in range(slots)]
    keys = list(range(slots))
    rows = []
    for frame in range(128):
        rng.shuffle(keys)
        for k in keys:
            words = [0] * m
            if family == "drift":
                if rng.randrange(32) == 0:
                    velocity[k] = rng.choice(speeds)
                pos[k] = (pos[k] + velocity[k]) % m
                if rng.randrange(16):
                    words[pos[k]] = 1 << rng.randrange(16)
                    if rng.randrange(5) == 0:
                        words[(pos[k] + 1) % m] = 1
            elif family == "blink":
                words[32 + (pos[k] + 13 * (frame % 2)) % 32] = 1
            elif family == "cycle":
                words[m - 3 + (frame + pos[k]) % 3] = 1
            elif family == "five":
                words[m - 5 + (frame + pos[k]) % 5] = 1
            elif family == "noise":
                words[m - 4 + rng.randrange(4)] = 1
            else:
                raise ValueError(family)
            rows.append((k, tuple(words)))
    return rows


def run(rows, slots, name, stats):
    """Measure actual callbacks, checking each completed prefix independently."""
    m = len(rows[0][1])
    trace = [0] * len(rows)
    events = tuple(enumerate(rows))

    def rule(j):
        def test(event):
            t, (_, words) = event
            flag = 1 << j
            assert not trace[t] & flag
            trace[t] |= flag
            return words[j] == 0
        return test

    checks = tuple(rule(j) for j in range(m))
    key = lambda event: event[1][0]
    if name == "direct":
        got = direct(iter(events), checks)
    elif name == "reverse":
        stats["init"] += m
        got = direct(iter(events), checks[::-1])
    elif name == "two":
        got = two(iter(events), checks, stats)
    elif name == "mtf":
        got = move_front(iter(events), checks, key, slots, stats)
    else:
        h = {"last": 0, "step": 1, "follow": 4}[name]
        got = predict(iter(events), checks, key, slots, horizon=h, stats=stats)

    want = [x for x in events if not any(x[1][1])]
    assert got == want and all(a is b for a, b in zip(got, want))
    base = work = 0
    for t, (_, words) in enumerate(rows):
        base += next((j + 1 for j, word in enumerate(words) if word), m)
        work += trace[t].bit_count()
        if name not in ("direct", "reverse", "mtf"):
            assert work * 8 <= base * 9
    stats["calls"] += work
    return got, want


def main():
    columns = "calls init keys reads writes budget probes scan steps".split()
    print("family method rows kept", *columns)
    saved = []
    for family in ("drift", "blink", "cycle", "five", "noise", "tight"):
        for name in ("direct", "reverse", "two", "mtf", "last", "step", "follow"):
            stats = Counter()
            total = kept = 0
            for seed in (271, 613):
                if family == "tight":
                    blank = (0,) * 64
                    a = (1,) + blank[1:]
                    b = (0, 1) + blank[2:]
                    rows = [(0, w) for w in [blank, a, a] + [b, a, a, a, a, a, a] * 128]
                    slots = 1
                else:
                    rows = tiles(seed, family)
                    slots = 8
                got, want = run(rows, slots, name, stats)
                total += len(rows)
                kept += len(got)
                saved.append((got, want))
                if family == "tight":
                    break
            print(family, name, total, kept, *(stats[c] for c in columns))
    for got, want in saved:
        assert got == want and all(a is b for a, b in zip(got, want))
    print("Ordered outputs, saved replies, no repeated checks and prefix guards passed.")


if __name__ == "__main__":
    main()
