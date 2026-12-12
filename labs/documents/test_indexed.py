"""Differential checks of fixed-width Unicode record splices."""
from random import Random

if __package__:
    from .indexed import ScalarIndex
    from .reuse import Edit
    from .workloads import category_index, gallery
else:
    from indexed import ScalarIndex
    from reuse import Edit
    from workloads import category_index, gallery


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
            z = x.update(s.encode(), lookahead=step % 7)
            assert z.source() == y.source() and z.join() == y.join()
            assert z.update(s.encode()).calls == 0
            x = y if step % 2 else z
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
    for invalid in (b"\x80", b"a\xed\xa0\x80", b"\xf0"):
        try:
            x.update(invalid)
        except UnicodeDecodeError:
            continue
        raise AssertionError("malformed snapshot accepted")
    y = x.replace(Edit(0, 2, b""))
    assert y.source() == y.join() == b""
    assert y.replace(Edit(0, 0, b"a")).join() == b"Ll"
    docs = gallery()
    first = ScalarIndex.build(docs[0], category_index, width=2)
    current = first
    for doc in docs[1:]:
        current = current.update(doc)
        assert current.source() == doc and current.join() == category_index(doc)
        assert current.processed_bytes < len(doc)//100
    assert first.source() == docs[0]
    for changed in (docs[0]*2, docs[0][::-1].hex().encode(), b"", docs[1]):
        current = current.update(changed)
        assert current.source() == changed and current.join() == category_index(changed)
    return cases


if __name__ == "__main__":
    print("Fixed-stride record edits", run())
