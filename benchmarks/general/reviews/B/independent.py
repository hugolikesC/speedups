"""Cold, exact sharing for two to four independent cursor loops. Python 3.10+."""

_END, _BELOW = 1 << 63, -1


def direct(load, jobs):
    out = []
    for k, stop, state, advance in jobs:
        while k < stop:
            k, state = advance(k, load(k), state)
        out.append(state)
    return tuple(out)


def overlap(jobs):
    for i in range(1, len(jobs)):
        for j in range(i):
            if jobs[i][0] < jobs[j][1] and jobs[j][0] < jobs[i][1]:
                return True
    return False


def together(load, jobs, mode="split"):
    """As in direct, but interleave equal requests. See review.md for assumptions."""
    m = len(jobs)
    split = mode == "split"
    if not 2 <= m <= 4 or (not split and not overlap(jobs)):
        return direct(load, jobs)
    end, choose = (_BELOW, max) if mode == "reverse" else (_END, min)
    heads = [k if k < stop else end for k, stop, _, _ in jobs]
    states = [job[2] for job in jobs]
    slots = range(m)
    watch = [True] * m if split else None
    later = None
    while True:
        k = choose(heads)
        if k == end:
            if later is None:
                return tuple(states)
            heads, later, watch = later, None, None
            end, choose = _BELOW, max
            continue
        item = load(k)
        for i in slots:
            if heads[i] != k:
                continue
            _, stop, _, advance = jobs[i]
            while True:
                nxt, states[i] = advance(k, item, states[i])
                if nxt != k:
                    break
            if nxt >= stop:
                heads[i] = end
                continue
            if watch is not None and watch[i]:
                watch[i] = False
                if nxt < k:
                    # Save only the next address. The payload still dies here.
                    if later is None:
                        later = [_BELOW] * m
                    later[i], heads[i] = nxt, end
                    continue
            heads[i] = nxt
        del item


def sweep(load, jobs, size, descending):
    """Strong specialized control. All jobs have known common direction and stop."""
    heads = [job[0] for job in jobs]
    states = [job[2] for job in jobs]
    span = range(max(heads), -1, -1) if descending else range(min(heads), size)
    slots = range(len(jobs))
    for k in span:
        fresh = True
        for i in slots:
            while heads[i] == k:
                if fresh:
                    item, fresh = load(k), False
                heads[i], states[i] = jobs[i][3](k, item, states[i])
        if not fresh:
            del item
    return tuple(states)


def planned(load, jobs, size, specs):
    """Use the archive reader's explicit directions, without predicting skips."""
    groups = ([], [])
    for i, spec in enumerate(specs):
        groups[spec[2] < 0].append(i)
    if not groups[0] or not groups[1]:
        return sweep(load, jobs, size, bool(groups[1]))
    out = [None] * len(jobs)
    for down, ids in enumerate(groups):
        part = [jobs[i] for i in ids]
        ans = direct(load, part) if len(ids) == 1 else sweep(load, part, size, down)
        for i, state in zip(ids, ans):
            out[i] = state
    return tuple(out)


# Synthetic archive. Each page contains four columns of 64 consecutive readings.
def source(seed, size):
    from random import Random
    from zlib import compress

    rng = Random(seed)

    def column():
        base = rng.randrange(16, 225)
        return b"".join(bytes([base + rng.randrange(-12, 13)]) * 8 for _ in range(8))

    raw = [tuple(column() for _ in range(4)) for _ in range(size)]
    return raw, tuple(compress(b"".join(cols)) for cols in raw)


def oracle(raw, specs):
    """Independent uncompressed reference. Keep the complete ordered answers."""
    replies = []
    for col, start, sign, threshold, gap in specs:
        k, answer = start, []
        while 0 <= k < len(raw):
            values = raw[k][col]
            answer.append((k, sum(values), max(values)))
            k += sign * (gap if max(values) < threshold else 1)
        replies.append(tuple(answer))
    return tuple(replies)


def workload():
    # Each spec is (column, first page, direction, alarm threshold, quiet stride).
    def policies(starts, sign):
        return tuple(zip((2, 0, 3, 1), starts, (sign,) * 4,
                         (150, 102, 170, 124), (4, 2, 7, 3)))

    yield "tiny", 93107, 6, policies((5, 5, 5, 5), -1)
    yield "forward", 58219, 137, policies((4, 0, 7, 2), 1)
    yield "backfill", 87361, 137, policies((132, 136, 128, 134), -1)
    yield "sparse", 41617, 769, tuple((i, i % 2, 1, 256, 96) for i in range(4))
    yield "interlaced", 73973, 128, tuple((i, i, 1, 256, 4) for i in range(4))
    yield "opposing", 21859, 64, ((1, 0, 1, 0, 1), (3, 63, -1, 0, 1))
    yield "decoy", 60539, 64, ((0, 1, -1, 0, 1), (1, 2, 1, 0, 1),
                              (2, 3, 1, 0, 1), (3, 4, 1, 0, 1))
    yield "mixed", 913321, 64, ((0, 0, 1, 256, 63), (1, 63, -1, 0, 1),
                               (2, 62, -1, 0, 1), (3, 61, -1, 0, 1))


def discovery(moves):
    """Replay nonterminal moves for diagnostics only. No sets in the scheduler."""
    seen, parked = set(), set()
    reads = 0
    for i, k, nxt in moves:
        if k == nxt or i in parked:
            continue
        reads += 1
        if i not in seen:
            seen.add(i)
            if nxt < k:
                parked.add(i)
    return len(seen), len(parked), reads


def run(pages, specs, mode):
    from functools import cache
    from weakref import ref
    from zlib import decompress

    size, m = len(pages), len(specs)
    previous = None
    loads, moves = [], []

    def load(k):
        nonlocal previous
        if mode != "memo" and previous is not None and previous() is not None:
            from gc import collect
            collect()
            assert previous() is None
        loads.append(k)
        value = memoryview(decompress(pages[k]))
        previous = ref(value)
        return value

    def job(i, col, start, sign, threshold, gap):
        def advance(k, page, results):
            column = page[64 * col:64 * col + 64]
            peak = max(column)
            results.append((k, sum(column), peak))
            nxt = k + (sign if peak >= threshold else sign * gap)
            if 0 <= nxt < size:
                moves.append((i, k, nxt))
            return (nxt if nxt >= 0 else size), results
        return start, size, [], advance

    jobs = tuple(job(i, *s) for i, s in enumerate(specs))
    probes = slots = extra = parked = reads = 0
    if mode == "memo":
        cached = cache(load)
        out = direct(cached, jobs)
        info = cached.cache_info()
        probes, slots = info.hits + info.misses, info.currsize
        cached.cache_clear()
    elif mode == "direct":
        out = direct(load, jobs)
    elif mode == "sweep":
        out = planned(load, jobs, size, specs)
    else:
        # Every measured pair of first ranges overlaps in the fixed controls.
        assert 2 <= m <= 4 and all(0 <= s[1] < size for s in specs)
        out = together(load, jobs, mode)
    replies = tuple(map(tuple, out))
    r, u = sum(map(len, out)), len(loads)
    assert r == len(moves) + m
    tests = r + m
    if mode == "sweep":
        tests = r
        for sign in (-1, 1):
            group = [s[1] for s in specs if s[2] == sign]
            if len(group) < 2:
                tests += len(group)
            else:
                span = max(group) + 1 if sign < 0 else size - min(group)
                tests += len(group) - 1 + span * len(group)
    elif mode not in ("direct", "memo"):
        if mode == "split":
            extra, parked, reads = discovery(moves)
            extra += m * bool(parked)
        else:
            extra = 2  # first pair passes the interval test
        repeats = sum(k == nxt for _, k, nxt in moves)
        tests += 2 * m * u + r + m + extra - repeats
    stats = (u, sum(len(pages[k]) for k in loads), 256 * u,
             tests, extra, parked, reads, probes, slots or int(bool(loads)))
    return replies, stats


def exhaustive():
    from functools import lru_cache
    from itertools import chain, combinations, combinations_with_replacement, permutations, product

    end = 1 << 62

    def plan(keys):
        def step(k, value, i):
            assert k == keys[i] and value == -k
            i += 1
            return (keys[i] if i < len(keys) else end), i
        return keys[0] if keys else end, end, 0, step

    calls = []

    def read(k):
        calls.append(k)
        return -k

    count = 0
    for m, base, length in ((2, 3, 3), (3, 2, 2), (4, 2, 2)):
        words = tuple(chain.from_iterable(product(range(base), repeat=n)
                                          for n in range(length + 1)))
        for streams in product(words, repeat=m):
            jobs = tuple(map(plan, streams))
            keys = set(chain.from_iterable(streams))
            for mode in ("fixed", "split"):
                calls.clear()
                assert together(read, jobs, mode) == tuple(map(len, streams))
                assert set(calls) == keys
                if sum(map(bool, streams)) >= 2:
                    if all(tuple(sorted(s)) == s for s in streams):
                        assert calls == sorted(keys)
                    if mode != "fixed" and all(tuple(sorted(s, reverse=True)) == s for s in streams):
                        assert len(calls) <= len(keys) + m - 1
            count += 1
    # A directory page unlocks a reverse scan. The second job changes direction.
    for n in (4, 9, 64, 257):
        tail = tuple(range(n - 1, 1, -1))
        streams = ((1, 0), (2,) + tail, tail)
        jobs = tuple(map(plan, streams))
        for mode, expected in (("fixed", n + 1), ("split", 2 * n - 2)):
            calls.clear()
            assert together(read, jobs, mode) == tuple(map(len, streams))
            assert len(calls) == expected
    # Offline optimum on strict streams. Try every exposed key and advance
    # all jobs at that key. Canonicalizing the tails removes label symmetry.
    @lru_cache(maxsize=2048)
    def best(streams):
        if not streams:
            return 0
        options = []
        for k in {s[0] for s in streams}:
            tails = (s[1:] if s[0] == k else s for s in streams)
            options.append(best(tuple(sorted(t for t in tails if t))))
        return 1 + min(options)

    def gap(streams):
        calls.clear()
        assert together(read, tuple(map(plan, streams))) == tuple(map(len, streams))
        optimum = best(tuple(sorted(streams)))
        b = sum(s[0] > s[-1] for s in streams)
        loss = len(calls) - optimum
        assert 0 <= loss <= (len(streams) - b) * b + max(0, b - 1)
        return loss

    words = [s for n in range(1, 5) for s in combinations(range(4), n)]
    words += [s[::-1] for s in words if len(s) > 1]
    exact = 0
    for m in (2, 3, 4):
        for streams in combinations_with_replacement(words, m):
            gap(streams)
            exact += 1
    tight = ((1, 3), (2, 4), (6, 5, 4, 3), (5, 2, 1))
    for streams in permutations(tight):
        assert gap(streams) == 5 and len(calls) == 11
    best.cache_clear()
    return count, exact


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions to run the checks")
    count, exact = exhaustive()
    print("Short stream batches", count)
    print("Four-key offline comparisons", exact, "plus 24 tight examples at gap five")
    saved = []
    for name, seed, size, specs in workload():
        raw, pages = source(seed, size)
        expected = oracle(raw, specs)
        r = sum(map(len, expected))
        distinct = len({k for answer in expected for k, _, _ in answer})
        print(f"{name} seed={seed} jobs={len(specs)} visits={r} distinct={distinct}")
        print("mode     loads  input_B decoded_B key_tests extra parked flags probes payloads")
        for mode in ("direct", "memo", "sweep", "fixed", "reverse", "split"):
            if mode == "reverse" and any(s[2] > 0 for s in specs):
                continue
            reply, stats = run(pages, specs, mode)
            assert reply == expected, (name, mode)
            if mode == "sweep":
                assert stats[0] == len({(spec[2], k) for spec, rows in zip(specs, reply)
                                        for k, _, _ in rows})
            if mode in ("memo", "reverse"):
                assert stats[0] == distinct
            saved.append((reply, expected))
            print(f"{mode:8s}", *(f"{x:7d}" for x in stats))
    assert all(reply == expected for reply, expected in saved)
    print("Saved replies rechecked", len(saved))


if __name__ == "__main__":
    main()
