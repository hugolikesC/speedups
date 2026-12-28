"""Differential and representation checks. Run with Python 3.10+."""

import trial


def shape(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for part in value:
            shape(part, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool, type(None))


def oracle(payload):
    tag, rows = payload
    output = []
    for old, new, gate, info in rows:
        assert len(old) == len(new) == len(gate) and set(gate) <= {0, 1}
        row = bytearray()
        for i, (x, y, allow) in enumerate(zip(old, new, gate)):
            if tag == "proof":
                before, after = bytes([x]), bytes([y])
                ok = (before.isupper() and after.isupper() or
                      before.islower() and after.islower())
            elif tag == "scan":
                ok = (x - info[i])**2 > (y - info[i])**2
            else:
                assert tag == "order"
                stock, pack = info
                ok = y in range(0, stock[i] + 1, pack[i])
            row.append(y if ok and allow else x)
        output.append(bytes(row))
    return tuple(output)


def check(payload, saved):
    expected = oracle(payload)
    for solver in (trial.optimized, trial.strong, trial.direct):
        answer = solver(payload)
        assert type(answer) is tuple and all(type(s) is bytes for s in answer)
        assert answer == expected, solver.__name__
        saved.append((answer, expected))
    return expected


def edge_cases(saved):
    for tag in ("proof", "order", "scan"):
        check((tag, ()), saved)
        rows = []
        for n in (0, 1, 7, 31, 32, 33, 63, 64, 65, 255, 256, 513):
            old = bytes((65, 97, 255, 0, 33, 48)[i % 6] for i in range(n))
            new = bytes((66, 98, 0, 255, 34, 49)[i % 6] for i in range(n))
            info = {"scan": bytes(127 + i % 2 for i in range(n)), "proof": None,
                    "order": (b"\xff" * n, bytes(1 + i % 3 for i in range(n)))}[tag]
            one = b"\x01" * n
            rows.extend(((old, old, one, info), (old, new, bytes(n), info),
                         (old, new, one, info)))
            sparse = bytes(i in (0, 31, 32, n-1) for i in range(n))
            rows.append((old, new, sparse, info))
            rows.append((old, bytes(a if g else b for a, b, g in zip(old, new, sparse)),
                         sparse, info))
        check((tag, tuple(rows + rows[::-1])), saved)
    # One-bit changes just below, on and above the selection threshold.
    for count in (31, 32, 33):
        check(("scan", ((b"a"*64, b"c"*64, b"\x01"*count + bytes(64-count),
                         b"c"*64),)), saved)
    # Ties in distance, punctuation, legal zero counts, exact stock limits.
    assert check(("scan", ((b"\x00\x04", b"\x02\x00", b"\1\1", b"\x01\x01"),)),
                 saved) == (b"\x00\x00",)
    assert check(("proof", ((b"Ab.c", b"XQya", b"\1"*4, None),)), saved) == (b"Xb.a",)
    assert check(("order", ((b"\x04"*3, bytes([0, 6, 8]), b"\1"*3,
                              (bytes([0, 6, 7]), bytes([2, 3, 1]))),)), saved) == (bytes([0, 6, 4]),)


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    samples = [trial.cases(seed) for seed in (1, 2)]
    for seed, sample in enumerate(samples, 1):
        assert type(sample) is dict and tuple(sample) == ("first", "second", "third", "adverse")
        for name, job in sample.items():
            assert job != samples[2-seed][name]
            shape(job)
            result = check(job, saved)
            shape(result)
            assert max(len(repr(job)), len(repr(result))) < 2**20
            size = changed = active = written = 0
            for (old, new, gate, _), row in zip(job[1], result):
                size += len(old)
                changed += sum(x != y for x, y in zip(old, new))
                active += sum(g for x, y, g in zip(old, new, gate) if x != y)
                written += sum(x != y for x, y in zip(old, row))
            assert 0 < written <= active < changed < size
            print(seed, name, "bytes / changed / eligible / accepted", size, changed, active, written)
        assert sample == trial.cases(seed)
    edge_cases(saved)
    assert all(answer == expected for answer, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
