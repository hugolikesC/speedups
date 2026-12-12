"""Differential checks of fixed-width Unicode record splices."""
from random import Random

if __package__:
    from .indexed import ScalarIndex
    from .reuse import Edit
    from .workloads import category_index
else:
    from indexed import ScalarIndex
    from reuse import Edit
    from workloads import category_index


def run():
    rng = Random(5902)
    alphabet = list("abc\x00éß£\r\n🙂世界हिन्दी\u0301")
    def text(n):
        return "".join(rng.choices(alphabet, k=n))

    cases = 0
    for limit in (4, 7, 13, 64, 4096):
        s = text(100)
        x = ScalarIndex.build(s.encode(), category_index, width=2, maximum=limit)
        for step in range(120):
            i, j = sorted(rng.choices(range(len(s)+1), k=2))
            if step % 4 == 0:
                j = i
            r = text(rng.randrange(22))
            op = Edit(len(s[:i].encode()), len(s[:j].encode()), r.encode())
            y = x.replace(op)
            assert x.source() == s.encode()
            s = s[:i]+r+s[j:]
            assert y.source() == s.encode()
            assert y.size == len(s.encode())
            assert y.join() == category_index(s.encode())
            assert y.processed_bytes <= len(r.encode())
            x = y
            cases += 1

    x = ScalarIndex.build("é".encode(), category_index, width=2)
    for e in (Edit(1, 1, b""), Edit(0, 1, b""), Edit(2, 3, b""), Edit(2, 2, b"\x80")):
        try:
            x.replace(e)
        except ValueError:
            continue
        raise AssertionError("bad edit accepted")
    for width in (0, 1, 3):
        try:
            ScalarIndex.build(b"abc", category_index, width=width)
        except ValueError:
            continue
        raise AssertionError("bad stride accepted")
    y = x.replace(Edit(0, 2, b""))
    assert y.source() == y.join() == b""
    assert y.replace(Edit(0, 0, b"a")).join() == b"Ll"
    return cases


if __name__ == "__main__":
    print("Fixed-stride record edits", run())
