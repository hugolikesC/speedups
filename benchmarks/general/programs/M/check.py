"""Exact checks for complete jobs and for every coefficient representation."""

from random import Random

import trial


def plain(obj, depth=0):
    assert depth <= 12
    if type(obj) is tuple:
        for elem in obj:
            plain(elem, depth + 1)
    elif type(obj) is int:
        assert obj.bit_length() <= 256
    elif type(obj) is str:
        assert obj.isascii()
    else:
        assert obj is None or type(obj) in (bool, bytes)


def compare(payload):
    plain(payload)
    expected = trial.direct(payload)
    plain(expected)
    for fn in (trial.optimized, trial.strong, trial.optimized):
        actual = fn(payload)
        plain(actual)
        assert actual == expected and all(type(v) is int for v in actual)
    return expected


def coefficients(a, b):
    n, m = len(a), len(b)
    offsets = range(1 - m, n)
    expected = tuple(sum(b[j] * a[i+j] for j in range(m) if 0 <= i+j < n)
                     for i in offsets)
    assert trial._scalar(a, b, None) == expected
    assert trial._packed(a, b, None) == expected
    if m <= n:
        starts = (n-m, 0) + tuple(range(n-m, -1, -1)) * 3
        scores = tuple(expected[i + m - 1] for i in starts)
        assert trial._scalar(a, b, starts) == scores
        assert trial._packed(a, b, starts) == scores


def boundaries():
    # At each width exercise the largest fitting all-positive middle
    # coefficient, and then cross into the next width or the fallback.
    ones = (1,) * 17
    for bits in (8, 16, 32, 64):
        for extra in (0, 1):
            pos = (2**bits - 1) // 17 + extra
            neg = (2**(bits - 1) - 1) // 17 + extra
            coefficients((pos,) * 17, ones)
            coefficients((-neg,) * 17, ones)
            coefficients(ones, (-neg,) * 17)
    coefficients((0,) * 40, (2**120,) * 20)
    coefficients((2**115, -2**111) * 20, (2**93, 2**65) * 10)
    coefficients(bytes(range(255, 191, -1)), (-2, 1, 0) * 10)
    coefficients((-2, -1, 0, 1) * 8, bytes(range(40)))
    for n in (11, 12, 13, 64):
        coefficients((-1,) * n, (1,) * n)
    assert compare(("cost", (3, -2, 5, 1), (2, 4), (2, 0, 1, 2))) == (14, -2, 16, 14)
    assert compare(("cost", (0,), (1,), ())) == ()
    assert compare(("journey", (0,) * 4, (0,) * 3)) == (12,)
    assert compare(("patch", 2, bytes((0, 255)), 1, b"\xff")) == (65025, 0)


def generated(seed):
    samples = trial.cases(seed)
    assert type(samples) is dict and list(samples) == ["first", "second", "third", "adverse"]
    assert samples == trial.cases(seed)
    for kind, payload in samples.items():
        expected = compare(payload)
        assert len(repr(payload)) < 2**20 and len(repr(expected)) < 2**20
        if kind == "second":
            assert sum(expected) == len(payload[1]) * len(payload[2])
        print(seed, kind, len(expected), "ordered answers verified")
    return samples


def synthetic(seed):
    draw = Random(seed).random
    for _ in range(32):
        n, m = int(draw()*68) + 1, int(draw()*66) + 1
        a = tuple(int(draw()*201) - 100 for _ in range(n))
        b = tuple(int(draw()*255) - 127 for _ in range(m))
        coefficients(a, b)
        left, right = tuple(map(abs, a)), tuple(map(abs, b))
        assert compare(("journey", left, right)) == compare(("journey", right, left))
    for width, height in ((1, 1), (3, 5), (8, 4), (18, 17)):
        image = bytes(int(draw()*256) for _ in range(width * height))
        for w in {1, width, width // 2 + 1}:
            for h in {1, height, height // 2 + 1}:
                patch = b"".join(image[j:j+w] for j in range(0, width * h, width))
                result = compare(("patch", width, image, w, patch))
                assert len(result) == (width - w + 1) * (height - h + 1)
                assert result[0] == min(result) == 0


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    first, other = generated(1), generated(2)
    assert all(first[k] != other[k] for k in first)
    boundaries()
    synthetic(1)
    synthetic(2)
    print("All representation, ordering and differential checks passed.")


if __name__ == "__main__":
    main()
