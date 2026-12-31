"""Validate notebook structure and byte ranges without computing answers."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    data, requests = result
    assert type(data) is bytes and len(data) == n and data.isascii()
    assert type(requests) is tuple and len(requests) == q
    assert result == generate(seed, n, q)
    assert data == generate(seed, n, 0)[0]

    previous, last_number, last_style = None, 0, None
    for line in data.split(b"\n")[:-1]:
        code, transect, terrain, marks, note = line.split(b" ", 4)
        assert re.fullmatch(rb"[ns][ew]-[0-9]{4}", code)
        assert re.fullmatch(rb"t0[1-7]", transect)
        assert terrain.isalpha() and terrain.islower()
        assert len(marks) in (20, 25, 30, 40)
        assert set(marks) <= set(b"CG?")
        assert b" " in note and note.islower()
        number = int(transect[1:])
        if code == previous:
            assert number == last_number + 1
            assert (terrain, len(marks)) == last_style
        else:
            assert number == 1
            if previous is not None:
                assert 3 <= last_number <= 7
                assert int(code[3:]) == int(previous[3:]) + 1
        previous, last_number, last_style = code, number, (terrain, len(marks))

    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int and 0 <= left < right <= n
        assert type(word) is bytes and 1 <= len(word) <= 64
        assert left == 0 or data[left - 1] == 10
        assert right == n or data[right - 1] == 10
    if n >= 127 and q >= 30:
        assert len({len(word) for _, _, word in requests}) >= 3
    if n >= 3000 and q >= 700:
        assert any(a == 0 and b == n for a, b, _ in requests)
        assert any(data[a:b].count(b"\n") == 1 for a, b, _ in requests)
        assert any(w in (b"CC", b"GG") and w + w[:1] in data[a:b]
                   for a, b, w in requests)


if __name__ == "__main__":
    for seed in (1, 2, 37):
        for n, q in ((1, 0), (1, 4), (17, 8), (127, 30), (3000, 700)):
            check(seed, n, q)
    assert generate(1, 3000, 700) != generate(2, 3000, 700)
    print("Generator checks passed")
