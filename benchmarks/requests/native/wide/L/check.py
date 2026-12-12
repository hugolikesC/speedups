"""Check the grid against a fresh recursive memo on every page."""

import workload as w


def _scalar(x):
    if type(x) is int:
        assert -10**18 <= x <= 10**18
    else:
        assert x is None or (type(x) in (str, bytes) and len(x) <= 2048)


class _Replay:
    def __init__(self, initial, count, compute):
        self.values = list(initial)
        self.reads = set()
        self.count, self.compute = count, compute
        self.grid = w.special(initial, count, compute)
        self.memo, self.depth = {}, {}

    def read(self, i):
        assert type(i) is int and 0 <= i < len(self.values)
        self.reads.add(i)
        return self.values[i]

    def answer(self, q):
        assert type(q) is int and 0 <= q < self.count
        if q not in self.memo:
            self.depth[q] = 1

            def ask(p):
                assert type(p) is int and 0 <= p < q
                result = self.answer(p)
                self.depth[q] = max(self.depth[q], 1 + self.depth[p])
                return result

            self.memo[q] = self.compute(q, self.read, ask)
            _scalar(self.memo[q])
        return self.memo[q]

    def page(self, edits, requests):
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 256
        for i, x in edits.items():
            assert type(i) is int and 0 <= i < len(self.values)
            _scalar(x)
            self.values[i] = x
        self.memo.clear()
        self.depth.clear()
        expected = tuple(self.answer(q) for q in requests)
        passed = edits.copy()
        actual = self.grid.apply(passed, requests)
        assert passed == edits
        passed.clear()
        assert type(actual) is tuple and len(actual) == len(expected)
        for q, got, want in zip(requests, actual, expected):
            assert type(got) is type(want) and got == want, (q, got, want)
        return actual


def _stream(seed):
    cases = w.cases(seed)
    assert list(cases) == ["bike-dock-heatmap"] and cases == w.cases(seed)
    initial, count, compute, frames = cases["bike-dock-heatmap"]
    assert type(initial) is tuple and 1100 <= len(initial) <= 16384
    assert type(count) is int and 1100 <= count <= 16384
    assert type(frames) is list and 64 <= len(frames) <= 160
    for x in initial:
        _scalar(x)

    run = _Replay(initial, count, compute)
    visited = set()
    total = pairs = depth = 0
    for edits, page in frames:
        run.page(edits, page)
        total += len(page)
        visited.update(run.memo)
        pairs += len(run.memo)
        depth = max(depth, max(run.depth.values(), default=0))
    assert 1800 <= total <= 20000 and pairs <= 80000 and 3 <= depth <= 24
    assert len(visited) == count
    print(f"seed {seed} | {len(run.reads)}/{len(initial)} inputs read, "
          f"{count} questions, {len(frames)} frames, "
          f"{total} requests, {pairs} reached pairs, depth {depth}")

    # Check every slot, including intermediate answers requested directly.
    fresh = _Replay(tuple(run.values), count, compute)
    for hi in range(count, 0, -256):
        page = tuple(range(hi - 1, max(-1, hi - 257), -1))
        assert run.page({}, page) == fresh.page({}, page)
    _edges(initial, count, compute)


def _edges(initial, count, compute):
    run = _Replay(initial, count, compute)
    hour, row, j = w._HOURS - 1, w._ROWS - 1, w._CELLS - 1
    site, qc = w._SITE + 5 * row, w._QC + hour
    obs, plan = w._OBS + j, w._PLAN + j
    label = w._DISPLAY + j
    detail = (label, w._SRC + j, w._VALUE + j, w._ROWS + row, label)
    first = run.page({0: 0, 1: 0, 2: 1, 3: 1, 4: 24, qc: 0, obs: 0, plan: 1,
                      site: 1, site + 1: 8, site + 2: 0, site + 3: 25}, detail)
    assert run.page({qc: 1}, (label,)) == ("!0",)
    run.page({1: 1, plan: 2, obs: 1}, ())
    assert run.page({}, (label,)) == ("!13%",)  # 12.5%, rounded up
    assert run.page({4: hour}, detail) == ("~25%", "plan", 2, 2, "~25%")
    run.page({0: 1, 2: 0, site + 4: 100}, ())
    assert run.page({}, (label,)) == ("~75%",)
    assert run.page({2: 1}, (label,)) == ("!~75%",)
    assert run.page({3: 0}, (label,)) == ("—",)
    assert run.page({site + 2: 9}, (label,)) == ("closed",)
    run.page({4: 24, obs: 100}, ())
    assert run.page({site + 2: 0}, (label,)) == ("!0%",)
    assert run.page({obs: None}, (label,)) == ("—",)
    assert first == ("!~1", "plan", 1, 2, "!~1")


if __name__ == "__main__":
    for _seed in (1, 2):
        _stream(_seed)
