"""Independent callback traversal and warehouse allocation invariants."""
from hashlib import sha256
import json

from workload import cases, special


def _scalar(v):
    return (v is None or (type(v) is int and abs(v) <= 10**18)
            or (type(v) in (str, bytes) and len(v) <= 2048))


def _same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(x) is type(y) for x, y in zip(actual, expected))
    assert actual == expected


def _reference(inputs, count, compute, page):
    # No cache survives this frame. Only the original page counts as demand.
    memo, heights = {}, {}

    def read(i):
        assert type(i) is int and 0 <= i < len(inputs)
        return inputs[i]

    def ask(q):
        assert type(q) is int and 0 <= q < count
        if q in memo:
            return memo[q]
        height = 1

        def child(p):
            nonlocal height
            assert type(p) is int and 0 <= p < q
            result = ask(p)
            height = max(height, heights[p] + 1)
            return result

        answer = compute(q, read, child)
        assert _scalar(answer) and height <= 24
        memo[q], heights[q] = answer, height
        return answer

    expected = tuple(map(ask, page))
    active = memo.copy()
    complete = tuple(map(ask, range(count)))
    del ask
    return expected, active, complete, max(heights.values())


def _allocation(data, a):
    # Independently sort the eligible robots. Deal single totes in rounds,
    # then verify the contiguous batches and the whole queue prefix.
    groups = [[] for _ in range(8)]
    for r in range(48):
        owner, mode, battery, minimum = data[4 * r : 4 * r + 4]
        if mode == "ready" and battery >= minimum:
            groups[owner].append(r)
            assert a[r] == owner
        else:
            assert all(a[r + k] is None for k in (0, 96, 144, 192))

    for s, group in enumerate(groups):
        first, pending, cap, cursor, gate = data[192 + 5 * s : 197 + 5 * s]
        assert a[48 + s] == sum(2**r for r in group)
        assert a[56 + s] == len(group)
        group.sort(key=lambda r: (r - cursor) % 48)
        work = 0 if gate == "paused" else min(pending, cap * len(group))
        assert (a[64 + s], a[88 + s]) == (work, pending - work)
        counts = [0] * len(group)
        for step in range(work):
            counts[step % len(group)] += 1
        base = min(counts, default=0)
        assert a[72 + s] == base and a[80 + s] == counts.count(base + 1)
        for rank, (r, take) in enumerate(zip(group, counts)):
            assert a[96 + r] == rank and a[144 + r] == take
            assert a[192 + r] == (first if take else None)
            first += take
    assert a[240:] == tuple(sum(a[k:k + 8]) for k in (56, 64, 88))


def _all_pages(engine, complete):
    # Reorder the internal questions and include duplicate positions and a singleton.
    order = tuple(reversed(range(len(complete))))
    for page in ((0,), order[:196] + (0, 0, 47, 242), order[196:], (242,), ()):
        _same(engine.apply({}, page), tuple(complete[q] for q in page))


def _stream(seed):
    samples = cases(seed)
    assert type(samples) is dict and list(samples) == ["tote-dispatch"]
    initial, count, compute, frames = samples["tote-dispatch"]
    assert type(initial) is tuple and len(initial) == 232 and all(map(_scalar, initial))
    assert type(count) is int and count == 243
    assert type(frames) is list and 60 <= len(frames) <= 160
    data = list(initial)
    live = special(initial, count, compute)
    audit = special(initial, count, compute)
    digest = sha256(json.dumps(initial).encode("ascii"))
    total = reached = depth = repeats = shared = stable = 0
    prev, last = (), {}
    saved = []
    for step, frame in enumerate(frames):
        assert type(frame) is tuple
        edits, page = frame
        assert type(edits) is dict and type(page) is tuple and len(page) <= 200
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(data) and _scalar(v)
            data[i] = v
        expected, active, all_values, height = _reference(data, count, compute, page)
        patch = edits.copy()
        answer = live.apply(patch, page)
        _same(answer, expected)
        assert patch == edits
        patch.clear()
        saved.append((answer, expected))
        _same(audit.apply(dict(reversed(edits.items())), ()), ())
        _all_pages(audit, all_values)
        _allocation(data, all_values)

        if 0 < step % 16 < 8:
            common = active.keys() & last.keys()
            shared += len(common)
            stable += sum(active[q] == last[q] for q in common)
        if page and page == prev and answer == saved[-2][0]:
            repeats += 1
        total += len(page)
        reached += len(active)
        depth = max(depth, height)
        prev, last = page, active
        digest.update(json.dumps((edits, page, answer)).encode("ascii"))

    assert 2000 <= total <= 20000 and reached <= 80000
    assert all(x == y for x, y in saved) and samples == cases(seed)
    print(f"seed {seed} | {total} requests | {reached} reached pairs | depth {depth}")
    print(f"  {stable}/{shared} quiet shared answers equal | {repeats} exact repeat pages")
    print(f"  SHA256 {digest.hexdigest()}")


def _transfers():
    _, count, compute, _ = cases(1)["tote-dispatch"]
    data = [0, "charging", 25, 25] * 48 + [0, 5, 2, 47, "open"] * 8
    engine = special(tuple(data), count, compute)

    def update(patch, page=()):
        for i, v in patch.items():
            data[i] = v
        expected, _, complete, _ = _reference(data, count, compute, page)
        _same(engine.apply(patch, page), expected)
        _allocation(data, complete)
        return complete

    page = (239, 47, 144, 145, 191, 192, 193, 239)
    update({}, page)
    # With cursor 47, the first five totes go to robots 47, 0 and 1.
    a = update({1: "ready", 5: "ready", 189: "ready", 8: 1, 9: "ready"}, page)
    assert tuple(a[q] for q in page) == (0, 0, 2, 1, 2, 2, 4, 0)
    b = update({0: 1, 8: 0})  # swap, preserving both counts
    assert a[56:96] == b[56:96] and a[48:50] != b[48:50]
    update({2: 24, 196: "paused"})
    update({193: 17, 194: 1, 195: 0})
    c = update({196: "open"}, page)
    assert c[57] == 0 and c[64] == 3
    _all_pages(engine, c)
    # Saturate one station, then remove every member.
    update({4 * r + 1: "ready" for r in range(48)})
    d = update({0: 0, 2: 25, 193: 10**6, 192: 10**12}, (48,))
    assert d[48] == (1 << 48) - 1
    _all_pages(engine, d)
    _all_pages(engine, update({4 * r + 1: "busy" for r in range(48)}))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for example in (1, 2):
        _stream(example)
    _transfers()
    print("OK")
