"""Toy Markdown inputs for the command-reference workload."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import build


def checked(docs):
    result = build(docs)
    assert type(result) is tuple and len(result) == 2 and result == build(docs)
    data, requests = result
    assert type(data) is bytes and len(data) < 131_072
    assert type(requests) is tuple and len(requests) == len(set(requests)) <= 1024
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int and 0 <= left < right <= len(data)
        assert not left or data[left - 1] == 10
        assert data[right - 1] == 10
        assert type(word) is bytes and 1 <= len(word) <= 64
    return result


def check():
    assert checked((("README.md", b"", ()),)) == (b"", ())

    first = "python3 -B run.py --input=data/café.csv --repeat=4\n".encode()
    second = b"$ cargo run -- --dataset reef --jobs 2 \\\n  --seed 17\n"
    docs = (
        ("A notes.md", b"# Measurements\n" + first, (0, 3, 1, 1)),
        ("Bench tests/水.md", b"\x60\x60\x60sh\n" + second + b"\x60\x60\x60\n", ()),
        ("Other.md", b"python run.py --unrelated\n", ()),
        ("README.md", b"", ()),
    )
    data, requests = checked(docs)
    assert data == first + second
    for word in (b"-B", b"--input", "café.csv".encode(), b"--repeat"):
        assert (0, len(data), word) in requests
        assert (0, len(first), word) in requests
        assert (len(first), len(data), word) in requests
    for word in (b"reef", b"--seed"):
        assert (len(first), len(data), word) in requests
        assert (0, len(first), word) not in requests

    exact = b"--" + b"x" * 62
    too_long = b"--" + b"y" * 63
    line = b"python bench.py " + exact + b" " + too_long + b"\n"
    extra = b"python bench.py --long " + b"z" * 2048
    assert checked((("Guide.md", line + extra, ()),)) == (line, ((0, len(line), exact),))

    quoted = b'python bench.py --input="small files/reef count.csv" --case Q\n'
    data, requests = checked((("Recipes.md", quoted, ()),))
    assert data == quoted
    assert tuple(word for _, _, word in requests) == (
        b"--input", b"reef count.csv", b"--case", b"Q",
    )

    docs = tuple(
        (
            f"bench/{i:04d}.md",
            f"python run.py --case sea{i:04d} --input water{i:04d}.tsv\n".encode(),
            ((i + 1) % 3500,),
        )
        for i in range(3500)
    )
    data, requests = checked(docs)
    width = len(docs[0][1])
    assert len(data) == 131_071 // width * width
    assert data.endswith(docs[len(data) // width - 1][1]) and len(requests) == 1024


if __name__ == "__main__":
    check()
    print("Toy document checks passed")
