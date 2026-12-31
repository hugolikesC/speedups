"""Verify the workload using only local toy examples."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2 and result == build(docs)
    data, requests = result
    assert type(data) is bytes and len(data) <= 131072
    assert type(requests) is tuple and len(requests) <= 1024
    assert len(requests) == len(set(requests))
    for item in requests:
        assert type(item) is tuple and len(item) == 3
        left, right, word = item
        assert type(left) is int and type(right) is int
        assert 0 <= left < right <= len(data)
        assert left == 0 or data[left - 1] == 10
        assert data[right - 1] == 10
        assert type(word) is bytes and 1 <= len(word) <= 64
    return result


def tiny_pages():
    assert checked((("empty.md", b"", ()),)) == (b"", ())
    assert checked((("open.md", b"plain\n```sh\n$ aaa\n", ()),)) == (b"", ())
    first = "$ aaa aaaaa café\n".encode()
    second = b"aaa next\n"
    a = first + second
    b = b"% tool aa\r\n"
    c = b"./other aaa\n"
    docs = (
        ("guide/a b.md", b"outside aaa\n````sh\n" + first + b"````\n~~~\n" +
         second + b"~~~\n", (1,)),
        ("guide/sub/λ.md", "例\n".encode() + b"  ~~~console\r\n" + b + b"~~~~\r\n", (0, 2)),
        ("root.md", b"```\n" + c + b"```", ()),
    )
    data, requests = checked(docs)
    assert data == a + b + c
    x, y, z = len(a), len(a + b), len(data)
    assert requests == (
        (0, x, b"aaa"), (x, y, b"aaa"), (0, y, b"aaa"), (0, z, b"aaa"),
        # The selected subdirectory contains only the second page.
        (x, y, b"tool"), (0, x, b"tool"), (0, z, b"tool"),
        (y, z, b"other"), (0, z, b"other"),
    )
    counts = tuple(sum(data.startswith(word, i, r) for i in range(l, r))
                   for l, r, word in requests)
    assert counts == (5, 0, 5, 6, 1, 0, 1, 1, 1)


def limits():
    token = b"x" * 64
    first = b"$ " + token + b"\n"
    page = b"```sh\n" + first + b"z" * 500 + b"\n```\n"
    assert checked((("cut.md", page, ()),)) == (first, ((0, len(first), token),))
    too_long = b"~~~\n" + token + b"x\n~~~\n"
    assert checked((("long.md", too_long, ()),)) == (b"", ())
    nested = b"````\n$ show\n```\n~~~\nnext\n````\n"
    assert checked((("nested.md", nested, ()),))[0] == b"$ show\n```\n~~~\nnext\n"

    docs = tuple(
        (f"unit{i // 100:02d}/page{i:04d}.md",
         b"~~~sh\n" + f"$ cmd{i:04d} ".encode().ljust(511, b"p") + b"\n~~~\n",
         ((i + 1) % 3000, (i - 1) % 3000))
        for i in range(3000)
    )
    data, queries = checked(docs)
    assert len(data) == 131072 and len(queries) == 1024
    assert len({word for _, _, word in queries}) == 256
    no_links = tuple((f"{i:03d}.md", b"~~~\nmake all\n~~~\n", ()) for i in range(257))
    assert checked(no_links)[0] == b"make all\n" * 256


if __name__ == "__main__":
    tiny_pages()
    limits()
    print("All documentation checks passed")
