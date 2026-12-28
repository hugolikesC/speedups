"""Differential checks and independent callback accounting."""

from experiment import cases, deadline, direct, frame, jump, raster


def verify(step, state, runs, total=0, finish=True):
    expected, base = direct(step, state, iter(runs), total)
    calls = produced = 0

    def observed(s, action):
        nonlocal calls, produced
        result = step(s, action)
        calls += 1
        produced += len(result[2])
        return result

    actual, w = jump(observed, state, iter(runs), total, finish_window=finish)
    n = sum(count for _, count in runs)
    assert actual == expected
    assert w.runs == base.runs == len(runs)
    assert calls == w.calls <= base.calls == n
    assert 0 <= w.jumps <= w.matches <= w.marks <= w.tests <= n // 8
    assert w.extra <= len(runs) and w.writes * 4 <= n - calls
    assert 8 * w.tile_bytes <= w.replay_bytes == len(actual[2]) - produced
    if len(runs) == 1 and w.jumps:
        assert 10 * calls < 3 * n
    return w


def orbit(state, action):
    transient, period, emit = action
    after = state + 1 if state + 1 < transient + period else transient
    piece = bytes([state % 256]) * (state % 4) if emit else b""
    return after, state % 11 - 6, piece


def main():
    verify(orbit, 0, (), -31)
    for _, step, state, runs in cases():
        verify(step, state, runs)
        verify(step, state, runs, finish=False)
    checks = 0
    for transient in (0, 1, 2, 3, 7, 8, 12, 16, 31):
        for period in (1, 2, 3, 4, 7, 8, 9, 16, 17, 31, 32, 33):
            width = 1 << (max(transient + 1, period) - 1).bit_length()
            hit = 9 * (width - 1 + period)
            close = 10 * width - 1
            for n in (0, 1, 63, 64, 71, 72, close - 1, close, hit - 1, hit,
                      hit + 1, hit + period, hit + 2 * period - 1):
                for emit in (False, True):
                    w = verify(orbit, 0, (((transient, period, emit), n),), -73)
                    if n >= max(64, hit):
                        assert w.jumps == 1
                    if width % period == 0 and n >= max(64, close):
                        assert w.jumps == 1
                    checks += 1

    for size in (0, 1, 173, 1024, 1025, 1536, 4096, 4097):
        w = verify(frame, 0, ((b"x" * size, 73),))
        assert w.matches == 1 and w.jumps == int(size <= 1024)

    runs = ((85, 4096), (193, 47), (1, 0), (7, 2013))
    whole, _ = jump(raster, 0, runs, 9)
    (state, total, part), _ = jump(raster, 0, ((85, 2317),), 9)
    (last, total, rest), _ = jump(raster, state, ((85, 1779),) + runs[1:], total)
    assert whole == (last, total, part + rest)
    assert jump(deadline, 0, ((5000, 9000),))[0] == (9000, 0, b"!")

    # Silent cycles need no byte repetition even beyond machine-size counts.
    count = 10**30
    result, work = jump(frame, 3, ((b"", count),), -5)
    assert result == (3, count - 5, b"") and work.calls == 1
    print(checks, "orbit checks plus examples, guards and split replay passed.")


if __name__ == "__main__":
    main()
