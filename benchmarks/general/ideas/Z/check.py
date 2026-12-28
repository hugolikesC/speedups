"""Small differential checks independent of the replay strategy."""

from itertools import product

from experiment import Work, answers, bounded, direct, examples, grouped, sweep


def change(state, item):
    # Order-sensitive, with None as a real state and no inverse operation.
    return None if item == 0 else (state, item)


def verify(rows, requests, widths):
    # Each oracle answer uses a fresh forward traversal, including overwritten work.
    expected = []
    for cut, wanted in requests:
        state = None
        for key, reset, arg in rows[:cut]:
            if key == wanted:
                state = arg if reset else change(state, arg)
        expected.append(state)

    for width in widths:
        for method in (bounded, direct, grouped, sweep):
            w = Work()
            saved = list(answers(method, rows, iter(requests), None, change, w, width))
            assert saved == expected and w.replies == len(expected)
            assert w.peak_keys <= width and w.peak_spans <= width
            assert w.batches == (len(requests) + width - 1) // width


def exhaustive():
    # Four record kinds at each position. Padding exercises reverse discovery
    # as well as unfinished windows at every possible relative reset position.
    kinds = ((-1, True, None), (-1, False, 1), (-2, True, 7), (-2, False, 2))
    pad = [(50 + i, True, i) for i in range(35)]
    for suffix in product(kinds, repeat=5):
        rows = pad + list(suffix)
        q = [(cut, key) for cut in range(35, 41) for key in (-1, -2)]
        q = q[::-2] + [(40, -1), (0, -2), (39, 999)] + q[::2]
        verify(rows, q, (3, 16))


def edge_cases():
    verify([], [], (1, 17))
    verify([], [(0, 2)] * 5, (1, 3, 5))
    verify([(7, True, 1), (7, True, 2)], [(2, 7), (1, 7), (1, 7)], (1, 3))
    rows = [(5, False, 3)] * 28 + [
        (5, True, None), (5, False, 1), (5, True, 4), (5, False, 2)
    ]
    q = [(c, 5) for c in (30, 28, 32, 31, 29, 30, 32, 0, 1)]
    verify(rows, q, (1, 2, 5, 9))
    verify(rows, q + [(32, 6), (22, 5)], (4, 11))
    verify([(0, False, 0), (1, False, 1)], [(1, 0), (2, 1)], (2,))

    # Partial guard success followed by a failed probe. No reads beyond the batch.
    seen = []
    def source():
        for cut in (29, 31, 32, 28):
            seen.append(cut)
            yield cut, 5

    w = Work()
    stream = answers(bounded, rows, source(), None, change, w, 3)
    assert next(stream) is None and seen == [29, 31, 32] and w.probes == 3
    prior = next(stream)
    assert next(stream) == (4, 2)
    assert len(list(stream)) == 1 and prior == 4
    assert seen == [29, 31, 32, 28]


def counters():
    class Counted:
        def __init__(self, rows):
            self.rows = rows
            self.visits = self.calls = 0

        def __getitem__(self, i):
            self.visits += 1
            return self.rows[i]

        def step(self, state, arg):
            self.calls += 1
            return state + arg

    for _, rows, q in examples():
        expected = None
        for method in (direct, grouped, sweep, bounded):
            log = Counted(rows)
            w = Work()
            got = list(answers(method, log, q, 0, log.step, w))
            assert log.visits == w.back + w.front + w.probes
            assert log.calls == w.steps
            if method is bounded:
                last = max(c for c, _ in q)
                assert w.back <= last // 8 and w.front <= last and w.probes <= len(q)
            if expected is None:
                expected = got
            assert got == expected


if __name__ == "__main__":
    edge_cases()
    exhaustive()
    counters()
    print("edge checks, 1024 exhaustive suffixes and counter checks passed")
