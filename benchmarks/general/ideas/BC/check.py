"""Small state-space and regression checks for shared prefix scans."""

from itertools import product

from experiment import MAX_ROWS, SIZES, Share, apps, compare


def emit(previous, digit):
    # Full input history is observable after every step.
    state = 10 * previous + digit
    return state, state


def transitions():
    # Include the empty source, shortening, growth and divergent branches.
    versions = [(c, rows) for c in (1, 2) for length in range(3)
                for rows in product((0, 1), repeat=length)]
    jobs = [(v, k) for v in versions for k in range(len(v[1]) + 1)]
    engine = Share(int, emit)
    for first, second in product(jobs, repeat=2):
        for v, k in (first, second, first):
            c, rows = v
            expected = tuple(int(str(c) + "".join(map(str, rows[:i])))
                             for i in range(1, k + 1))
            assert engine.get(v, k) == expected
            assert len(engine.values) == len(engine.history) <= MAX_ROWS
            assert 0 <= engine.checked <= len(engine.history)
            assert len(engine.answers) <= SIZES
    print("Ordered job pairs", len(jobs) ** 2)


def regressions():
    for _, begin, step, config, make in apps():
        rows = tuple(map(make, range(10)))
        base = (config, rows)
        cut = (config, rows[:3])
        change = (config, rows[:3] + (make(17),) + rows[4:])
        switch = (config + 1, rows)
        large = (config, tuple(map(make, range(MAX_ROWS + 1))))
        engine = Share(begin, step)
        saved = engine.get(base, 10)
        engine.get(cut, 2)
        assert engine.counts.compared == 2
        engine.get(large, 3)
        engine.get(change, 0)
        assert engine.get(base, 10) is saved
        assert engine.counts.steps == 13 and engine.counts.bypass == 1
        jobs = [(base, 10), (cut, 2), (change, 1), (change, 10),
                (switch, 3), (switch, 10), (base, 10), (large, 65),
                (change, 0), (cut, 3), (change, 10), (base, 10)]
        jobs.extend((base, k) for k in range(10, -1, -1))
        compare(begin, step, jobs)
    print("Revision and eviction regressions passed")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for the checks.")
    transitions()
    regressions()
