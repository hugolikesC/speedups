"""Check both streams and independent replays against a fresh memo per frame."""

import workload as w


def reference(state, count, compute, requests):
    memo, heights = {}, {}

    def read(i):
        assert type(i) is int and 0 <= i < len(state)
        return state[i]

    def visit(q):
        assert type(q) is int and 0 <= q < count
        if q not in memo:
            height = 1

            def ask(p):
                nonlocal height
                assert type(p) is int and 0 <= p < q
                answer = visit(p)
                height = max(height, 1 + heights[p])
                return answer

            value = compute(q, read, ask)
            assert type(value) is str and len(value.encode()) <= 2048
            assert height <= 24
            memo[q], heights[q] = value, height
        return memo[q]

    answers = tuple(map(visit, requests))
    del visit
    return answers, len(memo), max(heights.values(), default=0)


def check_input(i, value):
    assert type(i) is int and 0 <= i < w.EXPANDED + w.PRESETS
    if i < w.ROW:
        if value is None:
            assert i >= w.SPAN
        else:
            assert type(value) is str and len(value.encode()) <= 2048
    else:
        assert type(value) is int and 0 <= value <= (999 if i < w.EXPANDED else 1)


def check(seed):
    cases = w.cases(seed)
    assert list(cases) == ["print-manual"]
    initial, count, compute, frames = cases["print-manual"]
    assert type(initial) is tuple and len(initial) == 9608
    assert type(count) is int and count == 13384
    assert 64 <= len(frames) <= 160
    for i, value in enumerate(initial):
        check_input(i, value)
    state = list(initial)
    engine = w.special(initial, count, compute)
    untouched = w.special(initial, count, compute)
    assert untouched.apply({}, ()) == ()
    batch = {}

    def step(edits, requests):
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 256
        for i, value in edits.items():
            check_input(i, value)
            state[i] = value
        expected, pairs, depth = reference(state, count, compute, requests)
        batch.update(edits)
        actual = engine.apply(batch, requests)
        assert list(batch.items()) == list(edits.items())
        batch.clear()
        assert type(actual) is tuple and all(type(x) is str for x in actual)
        assert actual == expected
        return pairs, depth

    reached = total = depth = 0
    for edits, requests in frames:
        n, h = step(edits, requests)
        reached += n
        depth = max(depth, h)
        total += len(requests)
    assert 1800 <= total <= 20000 and total < reached <= 80000 and depth == 5
    assert w.cases(seed) == cases

    # Last option of the last page. Switch inheritance without changing text,
    # then edit English, change the hidden table and expand after a quiet frame.
    local, base = w.ROW - 1, w.SPAN - 1
    flag = len(initial) - 1
    label = 3 * w.SPAN + 15
    probe = (count - 1, w.PAGE - 1, w.TABLE - 1, local, label, base, count - 1)
    saved = untouched.apply({}, probe)
    step({flag: 0, local: None, base: "same", label: None}, probe)
    step({local: "same", base: "new", 15: "Grille"}, ())
    step({base: "changed", w.EXPANDED - 1: 0}, (count - 1, local))
    step({flag: 1, w.ROW - w.WIDTH: "Δ 🖨"}, probe)
    step({base: "e\u0301", local: None, flag: 0}, ())
    step({base: "é", flag: 1}, probe)
    step({local: "", label: "", 3 * w.SPAN + 17: None}, probe)
    step({0: "Top", w.SPAN: None, w.DEFAULT: 999, w.EXPANDED: 1}, (w.PAGE, 0, w.ROW))
    for end in range(count, 0, -256):
        step({}, tuple(range(end - 1, max(end - 257, -1), -1)))
    assert saved == untouched.apply({}, probe) == reference(initial, count, compute, probe)[0]
    print(f"seed {seed} passed, {total} requests, {reached} reached pairs, depth {depth}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable the checks")
    for test_seed in (1, 2):
        check(test_seed)
