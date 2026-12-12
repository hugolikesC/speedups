"""Reference traversal, arbitrary-page checks and incident controls."""

from workload import cases, special


def _scalar(v):
    if type(v) in (str, bytes):
        return len(v) <= 2048
    return v is None or (type(v) is int and abs(v) <= 10**18)


def _reference(raw, count, compute, requests):
    memo, depth = {}, {}

    def read(i):
        assert type(i) is int and 0 <= i < len(raw)
        return raw[i]

    def ask(q):
        assert type(q) is int and 0 <= q < count
        if q not in memo:
            depth[q] = 1

            def child(p):
                assert type(p) is int and 0 <= p < q
                result = ask(p)
                depth[q] = max(depth[q], 1 + depth[p])
                return result

            value = compute(q, read, child)
            assert _scalar(value)
            memo[q] = value
        return memo[q]

    answers = tuple(map(ask, requests))
    return answers, len(memo), max(depth.values(), default=0)


def _same(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for actual, want in zip(got, expected):
        assert type(actual) is type(want) and actual == want, (actual, want)


def _step(report, edits, page):
    transfer = edits.copy()
    output = report.apply(transfer, page)
    assert transfer == edits
    transfer.clear()
    return output


def _history(sample):
    assert type(sample) is tuple
    initial, count, compute, frames = sample
    assert type(initial) is tuple and len(initial) == 800 and all(map(_scalar, initial))
    assert type(count) is int and count == 640
    assert type(frames) is list and 60 <= len(frames) <= 160
    report = special(initial, count, compute)
    untouched = special(initial, count, compute)
    raw = list(initial)
    retained, views = [], []
    total = reached = longest = 0
    for frame in frames:
        assert type(frame) is tuple
        edits, page = frame
        assert type(edits) is dict and type(page) is tuple and len(page) <= 200
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(raw) and _scalar(v)
            raw[i] = v
        expected, size, depth = _reference(raw, count, compute, page)
        answer = _step(report, edits, page)
        _same(answer, expected)
        retained.append((answer, expected))
        total += len(page)
        reached += size
        longest = max(longest, depth)
        if page:
            assert len(set(page)) < len(page)
            views.append({q // 40 for q in page})
    assert 2000 <= total <= 20000 and reached <= 80000 and longest <= 24
    assert {len(req) for _, req in frames} == {0, 36, 60, 84}
    assert all(len(v) == 2 for v in views) and len(views) < len(frames)
    disjoint = sum(a.isdisjoint(b) for a, b in zip(views, views[1:]))
    assert disjoint > 0.9 * (len(views) - 1)

    # Check every ID in both initial and final state, after many intervening edits.
    fresh = special(tuple(raw), count, compute)
    reverse = tuple(reversed(range(count)))
    for i in range(0, count, 160):
        page = reverse[i:i + 160]
        begin = _reference(initial, count, compute, page)[0]
        end = _reference(raw, count, compute, page)[0]
        _same(untouched.apply({}, page), begin)
        _same(report.apply({}, page), end)
        _same(fresh.apply({}, page), end)
    for answer, expected in retained:
        _same(answer, expected)
    print(f"{total} requests, {reached} reached pairs, depth {longest}, "
          f"{disjoint}/{len(views) - 1} disjoint page transitions")


def _controls(sample):
    initial, count, compute, _ = sample
    report = special(initial, count, compute)
    raw = list(initial)

    def ask(edits, *page):
        for i, v in edits.items():
            raw[i] = v
        result = _step(report, edits, page)
        _same(result, _reference(raw, count, compute, page)[0])
        return result

    # Two readings, two sample counts, normal speed, incident, note and label.
    base = [4, 15]
    for i in range(6):
        base.extend((60, 4, 60, 4, 80, None, "", f"Site {i}"))
    assert ask(dict(enumerate(base))) == ()
    assert ask({}, 39, 38, 37, 36, 24, 18) == (None, None, 0, 6, 0, 75)
    assert ask({4: 40}, 18, 24) == (50, 2)
    assert ask({2: 53, 4: 39}, 12, 18, 24) == (14, 48, 2)
    assert ask({2: 54}, 38, 37, 24, 12, 24) == (0, 1, 3, 15, 3)
    assert ask({1: 16}, 24) == (2,)
    assert ask({4: 0}, 6, 24) == (0, 3)
    assert ask({3: 3}, 0, 12, 24) == (None, None, 2)
    assert ask({0: 5}, 36, 24) == (0, 1)
    assert ask({0: 4, 4: None, 8: "Draft."}, 30) == ("Site 0 — downstream data unavailable.",)

    # Publish a hidden draft, tie for the lead, edit offscreen and clear both.
    assert ask({7: "Closed"}, 39) == ("Site 0 — Closed. Draft.",)
    assert ask({15: "Closed", 16: "Bridge work."}, 38, 37) == (0, 2)
    ask({4: 60, 8: "Révision 🚧", 9: "North"})
    ask({79: 5}, 639, 40, 639)
    assert ask({}, 39) == ("North — Closed. Révision 🚧",)
    assert ask({7: None}, 39, 38) == ("Site 1 — Closed. Bridge work.", 1)
    assert ask({15: None}, 39, 37, 38, 24) == (None, 0, None, 0)
    assert ask({7: "Roadworks", 15: "Closed"}, 24, 25, 37, 38) == (4, 5, 2, 1)
    assert ask({15: "Roadworks"}, 24, 25, 37, 38) == (4, 4, 2, 0)
    assert ask({7: "Stalled bus"}, 24, 38, 39) == (4, 0, "North — Stalled bus. Révision 🚧")

    # The final junction exercises all three upper boundaries for text inputs.
    tail = dict(enumerate(base, 750))
    tail.update({797: "X" * 64, 798: "路" * 1000, 799: "Y" * 96})
    assert ask(tail, 638) == (5,)
    assert ask({}, 639) == ("Y" * 96 + " — " + "X" * 64 + ". " + "路" * 1000,)
    ask({}, *([639, 39, 30, 0] * 50))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for verification")
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and list(data) == ["corridor-comparison"]
        assert data == cases(seed)
        sample = data["corridor-comparison"]
        print(f"seed {seed}", end="  ")
        _history(sample)
        _controls(sample)
    print("Passed reference, boundary and arbitrary-page checks")


if __name__ == "__main__":
    main()
