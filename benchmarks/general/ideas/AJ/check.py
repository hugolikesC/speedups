"""Boundary, accounting and whole-result differential checks."""

from random import Random

from experiment import STRIDE, WINDOW, Work, _more, direct, examples, jump


def signed(state, action):
    delta = ((action - 128) << 70) + state
    fragment = bytes([state, action, 255])[:(action + state) % 4]
    return (state + action + 1) % 7, delta, fragment


def verify(data, step, initial):
    calls = 0

    def counted(q, a):
        nonlocal calls
        calls += 1
        return step(q, a)

    expected = direct(data, step, initial)
    got, w = jump(data, counted, initial)
    assert got == expected and tuple(map(type, got)) == (int, int, bytes)
    assert calls == w.calls <= len(data)
    skipped = len(data) - calls
    assert skipped % STRIDE == 0
    assert w.jumps <= w.trials <= w.candidates <= w.occupied <= w.probes
    assert w.probes <= len(data) // STRIDE
    if len(data) >= 5 * STRIDE:
        assert w.probes == calls // STRIDE + w.jumps
        assert w.batches == (calls + STRIDE - 1) // STRIDE
    assert 4 * w.trial_bytes <= calls
    assert w.extension_bytes <= 3 * skipped
    for count, width in ((w.trials, w.trial_bytes), (w.extensions, w.extension_bytes)):
        assert STRIDE * count <= width <= WINDOW * count
    assert w.scratch_bytes <= 2 * w.replay_bytes <= 2 * len(got[2])
    assert w.writes <= skipped // STRIDE
    return w


def switches():
    # Even a last-byte defect must stop replay before that entire copy.
    for period in (16, 48, 784, WINDOW):
        block = (bytes(range(256)) * 8)[:period]
        for good in range(1, 2 * (WINDOW // period) + 3):
            for defect in (0, period - 1):
                bad = bytearray(block)
                bad[defect] ^= 1
                data = b"abc" + block * (good + 1) + bad + block * (WINDOW // period)
                work = Work()
                assert _more(data, memoryview(data), 3, period, work) == good
                assert work.extension_bytes <= 3 * good * period


def check():
    switches()
    for name, step, data in examples():
        w = verify(data, step, 0)
        if name.endswith("-switch"):
            assert w.jumps >= 2
        if name == "decoy":
            got, unguarded = jump(data, step, guard=False)
            assert got == direct(data, step)
            assert w.jumps == unguarded.jumps == 0
            assert w.trial_bytes < unguarded.trial_bytes

    for n in range(161):
        verify(b"\x06" * n, signed, 5)
    for seed in (1, 2):
        rng = Random(seed)
        for size in (1, 3, 7, 16, 17, 32, 63, 127):
            word = bytes(rng.randrange(256) for _ in range(size))
            noise = bytes(rng.randrange(256) for _ in range(505))
            run = (word * (8000 // size + 1))[:8000]
            verify(run[:4095] + noise + run[4095:], signed, size % 7)
    w = verify(b"\x00" * 9713 + b"\xff" * 10007, signed, 6)
    assert w.jumps >= 2 and w.writes > w.jumps
    print("Boundary, replay and work-accounting checks passed.")


if __name__ == "__main__":
    check()
