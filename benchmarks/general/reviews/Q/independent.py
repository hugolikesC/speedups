"""Check or repair ordered pair events. Run with Python 3.10+ and assertions."""

from collections import Counter
from itertools import product
from random import Random


def scan(rows, event):
    """Return the right endpoints of qualifying adjacent pairs."""
    def events():
        if rows:
            left = rows[0]
            for j in range(1, len(rows)):
                right = rows[j]
                if event(left, right):
                    yield j
                left = right
    return tuple(events())


def certificate(rows, prior, edits, solve, valid, bound):
    """Standalone version of the reviewed contract for fixed-length rows."""
    if not edits:
        return prior
    ok = len(edits) * bound(len(rows)) <= len(rows) // 2
    if ok:
        ok = all(i >= 0 and valid(rows, prior, edits, i, x) for i, x in edits.items())
    for i, x in edits.items():
        rows[i] = x
    return prior if ok else solve(rows)


def local_test(event):
    def valid(rows, prior, edits, i, x):
        y = rows[i]
        if i:
            left = rows[i - 1]
            if event(left, y) != event(edits.get(i - 1, left), x):
                return False
        if i + 1 < len(rows):
            right = rows[i + 1]
            if event(y, right) != event(x, edits.get(i + 1, right)):
                return False
        return True
    return valid


BITS = 32


def toggled(words, lo, hi, count):
    """Stream changed positions in ascending order, including holes in the scan."""
    for word in range(lo, hi + 1):
        count["word_reads"] += 1
        bits = words.get(word, 0)
        while bits:
            count["extracts"] += 1
            yield word * BITS + (bits & -bits).bit_length() - 1
            bits &= bits - 1


def merge(prior, changes, count):
    """Read each input entry once. Omit matches, emit the other entries."""
    def existing():
        for position in prior:
            count["old_slots"] += 1
            yield position
    a, b = existing(), iter(changes)
    x, y = next(a, None), next(b, None)
    while x is not None and y is not None:
        count["merge_tests"] += 1
        if x < y:
            yield x
            x = next(a, None)
        else:
            count["merge_tests"] += 1
            if x == y:
                x = next(a, None)
            else:
                yield y
            y = next(b, None)
    if x is not None:
        yield x
        yield from a
    if y is not None:
        yield y
        yield from b


def stream(rows, prior, edits, event, solve, count, *, repair):
    """Check transitions while committing. Optionally repair via parity masks."""
    n = len(rows)
    budget = n // 2 - 3 * len(edits)
    words = {}
    lo, hi, net = n, -1, 0

    def record(j):
        nonlocal budget, lo, hi, net
        if not repair or budget < 3:
            budget = -1
            return
        budget -= 3  # Lookup, write, reserve for release.
        word, pos = divmod(j, BITS)
        bit = 1 << pos
        after = words.get(word, 0) ^ bit
        if after:
            words[word] = after
        else:
            del words[word]
        net += 1 if after & bit else -1
        lo, hi = min(lo, word), max(hi, word)
        count["updates"] += 2

    for i, x in edits.items():
        if i < 0:
            i += n
        if budget >= 0:
            y = rows[i]
            if i:
                left = rows[i - 1]
                if event(left, y) != event(left, x):
                    record(i)
            if budget >= 0 and i + 1 < n:
                right = rows[i + 1]
                if event(y, right) != event(x, right):
                    record(i + 1)
        rows[i] = x

    count["release"] += len(words)
    if budget < 0:
        return solve(rows)
    if not words:
        return prior
    cost = len(prior) + net + hi - lo + 1
    if cost > n:
        return solve(rows)
    count["merged"] += cost
    count["repairs"] += 1
    return tuple(merge(prior, toggled(words, lo, hi, count), count))


# The rest is measurement, fixtures and independent verification.
class Records(list):
    def __getitem__(self, i):
        self.count["reads"] += 1
        return super().__getitem__(i)

    def __setitem__(self, i, x):
        self.count["writes"] += 1
        super().__setitem__(i, x)


class Changes(dict):
    def items(self):
        for pair in super().items():
            self.count["pairs"] += 1
            yield pair

    def get(self, i, default):
        self.count["overlay"] += 1
        return super().get(i, default)


def work(t):
    return (t["reads"] + t["overlay"] + t["pairs"] - t["writes"]
            + t["updates"] + t["release"] + t["merged"])


def run(mode, initial, frames, rule, revise=certificate):
    rows, raw, t = Records(initial), list(initial), Counter()
    rows.count = t

    def event(a, b):
        t["predicates"] += 1
        return rule(a, b)

    def solve(data):
        t["solves"] += 1
        before = t["reads"]
        answer = scan(data, event)
        assert t["reads"] - before == len(data)
        t["scan"] += len(data)
        return answer

    def oracle():
        return tuple(j for j, (x, y) in enumerate(zip(raw, raw[1:]), 1) if rule(x, y))

    valid = local_test(event)
    old = solve(rows)
    saved = [(old, oracle())]
    t["slots"] = len(old)
    for edit in frames:
        patch = Changes(edit)
        patch.count = t
        start, solves = work(t), t["solves"]
        base = t["scan"] + t["merged"]
        if mode == "direct":
            for i, x in patch.items():
                rows[i] = x
            ans = solve(rows) if patch else old
        elif mode == "local":
            ans = revise(rows, old, patch, solve, valid, lambda n: 6)
        else:
            assert mode in ("fused", "repair", "reserve")
            # Reserve admits a mask only if all 2k possible flips will fit.
            allow = mode == "repair" or (mode == "reserve" and 18 * len(patch) <= len(rows))
            ans = stream(rows, old, patch, event, solve, t, repair=allow)
        materialized = t["scan"] + t["merged"] - base
        assert t["merged"] == t["old_slots"] + t["extracts"] + t["word_reads"]
        assert 0 <= materialized <= len(rows)
        assert 0 <= work(t) - start - materialized <= len(rows) // 2
        assert patch == edit
        for i, x in edit.items():
            raw[i] = x
        assert rows == raw
        expected = oracle()
        assert type(ans) is tuple and all(type(i) is int for i in ans)
        assert ans == expected
        saved.append((ans, expected))
        if t["solves"] == solves and ans is old:
            t["hits"] += 1
        else:
            t["slots"] += len(ans)
        old = ans
        patch.clear()
    assert all(answer == expected for answer, expected in saved)
    assert t["writes"] == sum(map(len, frames))
    t["local"] = t["reads"] - t["scan"] + t["overlay"] + t["pairs"] - t["writes"]
    t["extra"] = t["updates"] + t["release"] + t["merged"]
    t["work"] = work(t)
    t["all"] = t["work"] + t["slots"] + 2 * t["writes"]
    return t


def examples():
    n = 2048
    # Correct timestamps within sessions. Each 64th record follows a long gap.
    times = [60 * i + 1200 * (i // 64) for i in range(n)]
    gap = lambda a, b: b - a > 900
    yield "sessions", times, [
        {64 * t + j: times[64 * t + j] + 1 for j in range(4, 36, 4)}
        for t in range(32)], gap
    yield "wide", times, [
        {j: times[j] + t + 1 for j in range(1, 401, 2)}
        for t in range(32)], gap

    # The beginning of one signal excursion moves by one sample per frame.
    signal = [72 if 16 <= i % 64 < 32 else 44 for i in range(n)]
    yield "alarms", signal, [{64 * t + 16: 55} for t in range(32)], lambda a, b: a < 60 <= b
    # Identical alarm movement with 119 additional subthreshold corrections.
    quiet = [i for i, x in enumerate(signal) if x < 60][:119]
    yield "mixed", signal, [
        {64 * t + 16: 55, **{j: 10 + t for j in quiet}} for t in range(32)
    ], lambda a, b: a < 60 <= b

    # Run boundaries in a channel of categorical labels.
    cut = lambda a, b: a != b
    labels = [0] * n
    for i in range(4, n, 64):
        labels[i:i+2] = [1, 2]
    yield "relabel", labels, [
        {i + j: t + 2 + j for i in range(4, n, 64) for j in (0, 1)}
        for t in range(32)], cut
    late = [
        {**{1 + 4 * j: 2 + t for j in range(169)}, 1025 + 4 * t: 0}
        for t in range(32)]
    yield "late", [i % 2 for i in range(n)], late, cut
    yield "early", [i % 2 for i in range(n)], [
        dict(reversed(patch.items())) for patch in late], cut
    yield "reverse", [0] * n, [
        {2 + 3 * (20 * t + j): 1 for j in reversed(range(20))}
        for t in range(32)], cut
    # More toggles than the remaining verification budget can cover.
    state, frames = [0] * n, []
    for t in range(32):
        edit = {}
        for j in range(10 * t, 10 * t + 120):
            i = 4 * j + 2
            state[i] ^= 1
            edit[i] = state[i]
        frames.append(edit)
    yield "burst", [0] * n, frames, cut


def tests(revise):
    cut = lambda a, b: a != b
    # The change at 31 crosses words. Holes and endpoint edits still count.
    edges = [{-1: 1, 31: 1, 0: 1}, {31: 0, 0: 0, 512: 0}]
    counts = run("repair", [0] * 513, edges, cut, revise)
    assert counts["repairs"] == 2 and counts["word_reads"] == 34
    assert counts["extracts"] == 8 and counts["slots"] == 4
    small = list(product(range(3), repeat=3))
    for a, b in product(small, repeat=2):
        rows = [0] * 192
        rows[15:18] = a
        patch = {15 + i: b[i] for i in (2, 0, 1) if a[i] != b[i]}
        expected = (0, *a, 0)
        target = (0, *b, 0)
        stable = tuple(map(cut, expected, expected[1:])) == tuple(map(cut, target, target[1:]))
        for mode in ("local", "repair"):
            t = run(mode, rows, [patch], cut, revise)
            assert t["hits"] == stable and t["solves"] == 1 + (not stable and mode == "local")
    rng = Random(941)
    for n in (0, 1, 2, 11, 64, 257):
        rows = [rng.randrange(-5, 6) for _ in range(n)]
        patches = [{}, {-1: 4, n - 1: -2}] if n else [{}]
        if n:
            for k in (1, min(n, 2), n // 12, n // 6, n // 5, n):
                patches.extend({i: rng.randrange(-5, 6) for i in rng.sample(range(n), k)}
                               for _ in range(4))
        for rule in (cut, lambda x, y: x <= 0 < y, lambda x, y: y - x > 3):
            for mode in MODES:
                run(mode, rows, patches, rule, revise)


def source_tests(subject):
    """Exercise the original applications only if a reviewed module is supplied."""
    def order(rows):
        buckets = {}
        for i, v in enumerate(rows):
            buckets.setdefault(v, []).append(i)
        return tuple(i for v in sorted(buckets) for i in buckets[v])

    def ends(rows):
        first, cuts = 0, []
        while first < len(rows):
            used = rows[first]
            first += 1
            while first < len(rows) and used + 1 + rows[first] <= 72:
                used += 1 + rows[first]
                first += 1
            cuts.append(first)
        return tuple(cuts)

    def travel(rows):
        n = len(rows)
        d = [0] + [sum(r[0] for r in rows)] * (n - 1)
        for _ in range(n - 1):
            old = tuple(d)
            for i in range(1, n):
                a, b, c = rows[i]
                d[i] = min(a + old[i-1], b + old[(i+1) % n], c + old[(i-3) % n])
            if tuple(d) == old:
                break
        return tuple(d)

    rng = Random(126)
    for spec, oracle, n, draw in (
        (subject.RANK, order, 512, lambda: rng.randrange(-8, 9)),
        (subject.WRAP, ends, 1024, lambda: rng.choice((1, 2, 3, 35, 36, 70, 72))),
        (subject.TRIP, travel, 64, lambda: tuple(rng.randrange(4) for _ in range(3))),
    ):
        rows = [draw() for _ in range(n)]
        raw = rows.copy()
        answer = spec[0](rows)
        saved = [(answer, oracle(raw))]
        for tick in range(30):
            k = (0, 1, 2, 3, 7, n // 3)[tick % 6]
            patch = {i: draw() for i in rng.sample(range(n), k)}
            if tick % 10 == 0:
                patch.update({-1: draw(), n-1: draw()})
            for i, item in patch.items():
                raw[i] = item
            answer = subject.revise(rows, answer, patch, *spec)
            assert rows == raw and type(answer) is tuple
            saved.append((answer, oracle(raw)))
            patch.clear()
        assert all(answer == expected for answer, expected in saved)
    print("The three original applications passed 90 updates and saved replies.")


MODES = ("direct", "local", "fused", "repair", "reserve")


def main(subject=None):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    revise = certificate if subject is None else subject.revise
    if subject is not None:
        source_tests(subject)
    tests(revise)
    fields = "solves hits repairs scan local extra work slots writes predicates merge_tests all".split()
    print("case     mode   ", " ".join(f"{key:>6}" for key in fields))
    for name, rows, frames, rule in examples():
        current = rows.copy()
        for patch in frames:
            for i, value in patch.items():
                assert current[i] != value
                current[i] = value
        for mode in MODES:
            counts = run(mode, rows, frames, rule, revise)
            if subject is not None and mode == "local":
                assert counts == run(mode, rows, frames, rule)
            print(f"{name:8} {mode:7}", " ".join(f"{counts[k]:{max(6, len(k))}}" for k in fields))
    print("All ordered replies and saved snapshots passed.")


if __name__ == "__main__":
    main()
