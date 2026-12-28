"""Specialize a small decision policy without ever adding a real probe."""

from collections import Counter


def _direct(key, row, tests, policy, counts):
    answers = {}

    def ask(i):
        counts["live_asks"] += 1
        if i not in answers:
            answers[i] = tests[i](row)
        return answers[i]

    counts["live_runs"] += 1
    label = policy(key, ask)
    counts["real"] += len(answers)
    return label


def direct(rows, tests, policy):
    counts = Counter()
    return [_direct(k, r, tests, policy, counts) for k, r in rows], counts


def _solve(worlds, table, memo, counts):
    """Return total path length over these assignments, and a plan."""
    if worlds in memo:
        counts["memo_hits"] += 1
        return memo[worlds]
    counts["states"] += 1
    counts["labels_checked"] += len(worlds)
    first = worlds[0]
    label, common = table[first]
    same = True
    varying = 0
    for w in worlds:
        result, reads = table[w]
        same &= result == label
        common &= reads
        varying |= w ^ first

    if same:
        best = (0, label)
    else:
        # Restrict splits to probes already demanded on EVERY remaining row.
        choices = common & varying
        assert choices
        best = None
        while choices:
            bit = choices & -choices
            choices ^= bit
            counts["splits"] += 1
            counts["placements"] += len(worlds)
            low, high = [], []
            for w in worlds:
                (high if w & bit else low).append(w)
            a, left = _solve(tuple(low), table, memo, counts)
            b, right = _solve(tuple(high), table, memo, counts)
            cost = len(worlds) + a + b
            if best is None or cost < best[0]:
                best = (cost, (bit.bit_length() - 1, left, right))
    memo[worlds] = best
    return best


def _compile(key, width, policy, counts):
    table = []
    counts["builds"] += 1
    for w in range(1 << width):
        reads = 0

        def ask(i):
            nonlocal reads
            counts["sim_asks"] += 1
            reads |= 1 << i
            return bool(w & (1 << i))

        label = policy(key, ask)
        table.append((label, reads))
    counts["sim_runs"] += len(table)
    cost, plan = _solve(tuple(range(len(table))), table, {}, counts)
    if cost == sum(mask.bit_count() for _, mask in table):
        # Pointwise subset plus equal total implies zero savings on every row.
        counts["declined"] += 1
        return None
    return plan


def transform(rows, tests, policy):
    if not 1 <= len(tests) <= 3:
        return direct(rows, tests, policy)
    cache = {}
    counts = Counter()
    output = []
    for key, row in rows:
        counts["lookups"] += 1
        entry = cache.get(key)
        if entry is None and len(cache) < 16:
            entry = cache[key] = [0, None]
            counts["inserts"] += 1
        if entry is not None and entry[0] < 5:
            entry[0] += 1
            counts["updates"] += 1
            if entry[0] == 5:
                entry[1] = _compile(key, len(tests), policy, counts)
        if entry is None or entry[1] is None:
            output.append(_direct(key, row, tests, policy, counts))
            continue
        plan = entry[1]
        counts["planned"] += 1
        while type(plan) is tuple:
            i, low, high = plan
            counts["real"] += 1
            counts["steps"] += 1
            plan = high if tests[i](row) else low
        output.append(plan)
    return output, counts


# Policies and separate hand-written short-circuit controls.
def clipped(threshold, ask):
    return int(ask(0) + ask(1) + ask(2) >= threshold)


def clipped_fast(threshold, ask):
    for i in range(3):
        threshold -= ask(i)
        if threshold <= 0:
            return 1
        if threshold > 2 - i:
            return 0


def dispatch(express, ask):
    depot = 1 if ask(0) else 2 if ask(1) else 0
    courier = ask(2)
    return depot if courier or not express else 0


def dispatch_fast(express, ask):
    if express and not ask(2):
        return 0
    return 1 if ask(0) else 2 if ask(1) else 0


def tags(profile, ask):
    present = sum(ask(i) << i for i in range(3))
    return present & profile


def tags_fast(profile, ask):
    return sum(ask(i) << i for i in range(3) if profile & (1 << i))


def parity(key, ask):
    return int(ask(0) ^ ask(1) ^ ask(2))


def _rows(kind, keys):
    for repeat in range(16):
        for w in range(8):
            for key in keys:
                positions = [(repeat * 11 + key + i * 43) % 128 for i in range(3)]
                if kind == "tags":
                    row = [9] * 128
                    for i, pos in enumerate(positions):
                        if w & (1 << i):
                            row[pos] = i
                    yield key, tuple(row)
                else:
                    channels = []
                    for i, pos in enumerate(positions):
                        values = [1 + repeat] * 128
                        if kind == "clipped":
                            if w & (1 << i):
                                values[pos] = 255
                        elif not w & (1 << i):
                            values[pos] = -1
                        channels.append(tuple(values))
                    yield key, tuple(channels)


def demo():
    pixels = tuple(lambda r, i=i: max(r[i]) == 255 for i in range(3))
    slack = tuple(lambda r, i=i: min(r[i]) >= 0 for i in range(3))
    markers = tuple(lambda r, i=i: r.count(i) > 0 for i in range(3))
    simple = tuple(lambda w, i=i: bool(w & (1 << i)) for i in range(3))
    for name, rows, tests, policy, expert in (
        ("clipped", list(_rows("clipped", (1, 2, 3))), pixels, clipped, clipped_fast),
        ("dispatch", list(_rows("dispatch", (0, 1))), slack, dispatch, dispatch_fast),
        ("tags", list(_rows("tags", (1, 2, 3, 7))), markers, tags, tags_fast),
        ("parity", [(0, i % 8) for i in range(128)], simple, parity, None),
        ("unique", [(i, i % 8) for i in range(128)], simple, parity, None),
        ("short", [(0, i) for i in range(5)], simple, parity, None),
    ):
        expected, base = direct(rows, tests, policy)
        output, auto = transform(rows, tests, policy)
        assert output == expected and auto["real"] <= base["real"]
        print(name, len(rows), "direct", dict(base))
        print("automatic", dict(auto))
        if expert:
            manual, hand = direct(rows, tests, expert)
            assert manual == expected
            print("hand", dict(hand))


if __name__ == "__main__":
    demo()
