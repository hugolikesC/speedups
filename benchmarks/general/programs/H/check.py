"""Independent output and input-contract checks. No timer or third-party library."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


def load():
    spec = spec_from_file_location("byte_projection_test", Path(__file__).with_name("trial.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plain(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            plain(item, depth+1)
    elif type(value) is str:
        assert value.isascii()
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert type(value) in (bytes, bool, type(None))


def oracle(payload):
    kind, spec, fields = payload

    def read(indices):
        return tuple(bytes(field[i] for i in indices) for field in fields)

    if kind == "resize":
        return tuple(bytes(row[((2*x+1)*len(row)) // (2*spec)] for x in range(spec))
                     for row in fields)
    if kind == "finish":
        ranking = sorted((score, i) for i, score in enumerate(spec))
        ids = tuple(i for score, i in ranking)
        return ids, tuple(score for score, i in ranking), read(ids)
    if kind == "calendar":
        day, closed = spec
        keep = []
        for i, flag in enumerate(closed):
            if day not in (5, 6) and flag == 0:
                keep.append(i)
            day = (day+1) % 7
        return tuple(keep), read(keep)
    assert kind == "picklist"
    return read(spec)


def check_job(module, payload, saved):
    plain(payload)
    snapshot = repr(payload)
    assert len(snapshot) < 1 << 20
    expected = oracle(payload)
    for fn in (module.optimized, module.strong, module.direct):
        result = fn(payload)
        assert result == expected and repr(payload) == snapshot
        plain(result)
        assert len(repr(result)) < 1 << 20
        saved.append((result, expected))


def covers(module):
    # Enumerate local reversals and jumps. Repeating a coordinate keeps each
    # complete group above the cutoff without changing the minimum cover.
    fields = (bytes(range(256))*2, b"A"*256+b"B"*256, b"X"*512, b"Y"*512)
    for seq in product((0, 254, 256, 511), repeat=5):
        costs = [0]
        for end in range(1, len(seq)+1):
            costs.append(1 + min(costs[i] for i in range(end)
                                 if max(seq[i:end])-min(seq[i:end]) < 256))
        order = tuple(x for x in seq for _ in range(16))
        groups = module._windows(order, 512)
        assert len(groups) == costs[-1]
        current = 0
        for start, end, base in groups:
            assert 0 <= base <= 256 and start == current < end
            assert all(base <= x < base+256 for x in order[start:end])
            current = end
        assert current == len(order)
        assert module.gather(order, fields) == oracle(("picklist", order, fields))
    late_jump = tuple(range(260)) + (700,)*25
    assert module._windows(late_jump, 701) is None
    rows = tuple(bytes((i+j) % 256 for i in range(701)) for j in range(5))
    assert module.gather(late_jump, rows) == oracle(("picklist", late_jump, rows))


def boundaries(module):
    # A byte has all 256 possible values here. Repeating a field must be safe.
    for width in (1, 15, 255, 256, 257, 511, 512, 513, 1025):
        data = (bytes(range(256))*5)[:width]
        rows = (data, data[::-1], b" "*width, data, b"\xff"*width)
        a = tuple(range(width))
        for order in ((), (width-1,), a, a[::-1], a[::2], (0, width-1)*24,
                      (0,)*15 + (width-1,)*16, (0,)*16 + (width-1,)*17,
                      (width-1,)*24, a[:128]+a[-255:]+a[:80], a+a[::-1]+a):
            for fields in (rows[:1], rows[:3], rows[:4], rows):
                expected = tuple(bytes(field[i] for i in order) for field in fields)
                assert module.gather(order, fields) == expected
                assert module.strong(("picklist", order, fields)) == expected

    # Check fixed-width row selection by expanding each row into byte positions.
    for flags in product((0, 1), repeat=8):
        for width in (1, 3, 40):
            field = (bytes(range(256))*2)[:8*width]
            positions = tuple(i for i in range(len(field)) if flags[i//width])
            expected = b"".join(field[j*width:(j+1)*width] for j in range(8) if flags[j])
            assert module.gather(positions, (field,)*4) == (expected,)*4


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    m = load()
    names = m.label()
    plain(names)
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(x) is str and 0 < len(x) <= 80 for x in names)
    saved = []
    first = m.cases(1)
    for seed in (1, 2):
        jobs = m.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == m.cases(seed)
        for key, job in jobs.items():
            if seed == 2:
                assert job != first[key] and oracle(job) != oracle(first[key])
            check_job(m, job, saved)

    fields = (b"abcd", b"1234", b"\0\xff\0\xff", b"abcd")
    for size in (0, 1, 2, 4, 5, 11, 80):
        check_job(m, ("resize", size, fields), saved)
    for scores in ((2, 2, 1, 2), (1, 1, 1, 1), (3, 2, 1, 0)):
        check_job(m, ("finish", scores, fields), saved)
    for day in range(7):
        for closed in (bytes(4), bytes([1])*4, bytes([1, 0, 0, 1])):
            check_job(m, ("calendar", (day, closed), fields), saved)
    for requests in ((), (1,), (3, 2, 2, 0), (1, 2, 3, 0)*20):
        check_job(m, ("picklist", requests, fields), saved)
    assert m.optimized(("resize", 6, (b"ABC",))) == (b"AABBCC",)
    boundaries(m)
    covers(m)
    for result, expected in saved:
        assert result == expected
    print("OK", len(saved), "saved replies, both seeds, 1024 optimal covers and 768 mask projections")


if __name__ == "__main__":
    main()
