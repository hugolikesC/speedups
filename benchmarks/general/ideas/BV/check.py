"""Independent scalar oracle for the batch remapper."""

from itertools import product

from experiment import _Meter, _programs, direct, fused, remap


def _scalar(blocks, tables):
    answer = []
    for block in blocks:
        out = bytearray()
        for x in block:
            for table in tables:
                x = table[x]
            out.append(x)
        answer.append(out)
    return answer


def _check(blocks, tables):
    old_data = list(map(bytes, blocks))
    old_tables = list(map(bytes, tables))
    expected = _scalar(blocks, tables)
    assert direct(blocks, tables) == fused(blocks, tables) == expected
    actual = remap(blocks, tables)
    assert type(actual) is list and actual == expected
    assert all(type(b) is bytearray for b in actual)
    if actual:
        actual[0][0] ^= 255
        assert actual[1:] == expected[1:]
    assert old_data == list(map(bytes, blocks))
    assert old_tables == list(map(bytes, tables))

    audit = _Meter()
    assert remap(blocks, tables, audit.translate, audit.size) == expected
    k, n, b = len(tables), sum(map(len, blocks)), len(blocks)
    # Among the two schedules use fewest bytes, then fewest buffers.
    assert (sum(audit.writes), len(audit.writes)) == min(
        (k * n, k * b), (n + 256 * (k - 1), b + k - 1)
    )
    assert audit.probes <= min(255, b)


def _main():
    alphabet = bytearray(range(256))
    inc = bytearray((x + 1) % 256 for x in alphabet)
    half = bytearray(x // 2 for x in alphabet)
    assert half[inc[0]] != inc[half[0]]
    choices = (alphabet, inc, half, bytearray([5]) * 256)
    cases = 0
    for tables in product(choices, repeat=3):
        _check([alphabet, alphabet], tables)
        cases += 1

    for tables in (*_programs(), (inc,), (inc, half) * 32):
        _check([], tables)
        cases += 1
        for n in (1, 2, 31, 128, 254, 255, 256, 257, 258, 512):
            data = (alphabet * 2)[:n]
            _check([data], tables)
            _check([data[i:i + 1] for i in range(n)], tables)
            cases += 2
            if n > 1:
                _check([data[:1], data[1:]], tables)
                _check([data[1:], data[:1]], tables)
                cases += 2
    print(cases, "scalar differential and allocation checks passed")


if __name__ == "__main__":
    _main()
