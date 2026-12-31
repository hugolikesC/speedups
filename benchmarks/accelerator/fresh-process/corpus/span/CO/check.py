"""Check the range inputs on synthetic documents only."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2
    assert result == build(docs)
    values, requests = result
    assert type(values) is tuple and len(values) < 65_536
    assert all(type(v) is int and 0 <= v < 2**31 for v in values)
    assert type(requests) is tuple and 0 < len(requests) <= 1024
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        left, right = pair
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= len(values)
    return result


def main():
    assert checked((("empty.md", b"", ()),)) == ((), ((0, 0),))
    assert checked((("blank.md", b"\n", ()),)) == ((0,), ((0, 1),))

    docs = (
        ("A.md", "# A\né\n".encode(), (2, 0, 0, 0)),
        ("folder/How to.md", "# β\r\n猫\r\n## C\r\n\r\n## D\r\n".encode(), (2,)),
        ("other.md", "# H\n𝄞\r# J\n".encode(), (1, 1, 1)),
    )
    assert checked(docs) == (
        (3, 4, 3, 4, 3, 4, 0, 4, 3, 2),
        ((0, 3), (3, 8), (8, 10), (1, 2), (4, 8), (9, 10),
         (3, 3), (6, 7), (8, 8)),
    )

    lines = (
        b"# Start", b"````python", b"# fake", b"```", b"## fake",
        b"````", b"  ## Real", b"   ~~~", b"### fake", b"~~~  ",
        b"####### no", b"   #Next", b"\t#no", b"# End",
    )
    assert checked((("guide.md", b"\n".join(lines), ()),)) == (
        tuple(map(len, lines)), ((0, 14), (1, 13), (7, 13), (14, 14)),
    )

    # Equal link counts leave path order to decide which pages fit.
    small = tuple(
        (
            f"pages/{i:04d}.md",
            f"# {i:04d}\n".encode() + b"x" * (i % 17) + b"\n## Q\n?\n",
            ((i + 1) % 3001,),
        )
        for i in range(3001)
    )
    values, requests = checked(small)
    assert (len(values), len(requests)) == (2048, 1024)
    for i in range(512):
        base = 4 * i
        assert values[base:base + 4] == (6, i % 17, 4, 1)
        assert requests[i] == (base, base + 4)
        assert requests[512 + i] == (base + 1, base + 4)

    page = b"# X\n" + b"a\n" * 4094 + b"bb\ncc\n"
    values, requests = checked(tuple((f"{i:02d}.md", page, ()) for i in range(17)))
    assert len(values) == 65_535 and len(requests) == 32
    assert values[4095:4097] == (2, 3) and values[-1] == 1
    assert requests[15] == (61440, 65535) and requests[-1] == (61441, 65535)
    print("Document checks passed")


if __name__ == "__main__":
    main()
