"""Exact output checks and deterministic counts of bytes sent to each kernel."""

from random import Random

from trial import _blocks, _extend, _jump, _kernel, cases, direct, label, optimized, strong


def oracle(job):
    kind, state, data = job
    out = []
    total = 0
    if kind == 'relay':
        level, active = state
        for x in data:
            level = max(0, min(5, level + 2*x - 1))
            now = level == 5 or (active and level > 0)
            if now != active:
                out.append(ord('+' if now else '-'))
            total += now
            active = now
        state = level, active
    elif kind == 'pack':
        free = 32 - state
        for weight in data:
            if weight > free:
                out.append(32 - free)
                total += free
                free = 32
            free -= weight
        state = 32 - free
    else:
        accumulator = state
        for shade in data:
            accumulator += shade
            next_total = accumulator // 256
            out.append(next_total - total)
            total = next_total
        state = accumulator % 256
    return state, total, bytes(out)


def valid(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            valid(item, depth + 1)
    elif type(value) is str:
        assert value.isascii()
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert type(value) in (bytes, bool, type(None))


def check(job):
    expected = oracle(job)
    for f in (direct, strong, optimized):
        actual = f(job)
        assert actual == expected
        assert type(actual[1]) is int and type(actual[2]) is bytes
        if job[0] == 'relay':
            assert type(actual[0][1]) is bool
    return expected


def count(algorithm, job, expected):
    kind, state, data = job
    kernel = _kernel(kind)
    calls = visits = 0

    def observed(control, block):
        nonlocal calls, visits
        calls += 1
        visits += len(block)
        return kernel(control, block)

    assert algorithm(observed, state, data) == expected
    assert visits <= len(data)
    return calls, visits


def examples():
    labels = label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    print('seed case input output strong_calls strong_bytes jump_calls jump_bytes')
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('first', 'second', 'third', 'adverse')
        assert jobs == cases(seed)
        for name, job in jobs.items():
            expected = check(job)
            for value in (job, expected):
                valid(value)
                assert len(repr(value)) < 2**20
            print(seed, name, len(job[2]), len(expected[2]),
                  *count(_blocks, job, expected), *count(_jump, job, expected))
            saved.append((job, optimized(job), expected))
    assert all(x[0] != y[0] for x, y in zip(saved[:4], saved[4:]))
    for job, reply, expected in reversed(saved):
        assert reply == expected == optimized(job)


def stress():
    for n in (0, 1, 15, 16, 31, 127, 128, 255, 256, 257, 511, 512, 1023, 1024, 1025, 4099):
        check(('relay', (4, True), (b'\0' * 6 + b'\1' * 5) * (n // 11) + b'\0' * (n % 11)))
        check(('pack', 32, (b'\x01\x20' * (n // 2 + 1))[:n]))
        for shade in (0, 32, 127, 255):
            check(('raster', 255, bytes((shade,)) * n))
    for seed in (1, 2):
        rng = Random(seed)
        noise = bytes(int(256 * rng.random()) for _ in range(18000))
        check(('raster', 63, noise))
        check(('pack', 31, bytes(1 + x % 32 for x in noise)))
        for width in (1, 3, 7, 9, 15, 16, 17, 128):
            motif = noise[:width]
            data = motif * (2100 // width) + noise[211:244] + motif[::-1] * 31
            check(('raster', 41, data))
            check(('relay', (3, False), bytes(x & 1 for x in data)))
    for width in (1, 3, 16, 31, 97, 128, 255, 256):
        word = bytes(range(width))
        for copies in (0, 1, 2, 7, 33, 1024 // width, 2049 // width):
            prefix = b'!' + word * copies
            tail = word[:-1] + bytes((word[-1] ^ 1,)) + word
            assert _extend(prefix + tail, 1, word) == len(prefix)


if __name__ == '__main__':
    examples()
    stress()
    print('All checks passed.')
