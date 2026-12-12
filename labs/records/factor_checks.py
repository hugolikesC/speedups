"""Check reversible grouping and the score against all tiny set partitions."""

from functools import lru_cache
from itertools import combinations_with_replacement
import json
from random import Random

if __package__:
    from .factor import factor
    from .workloads import generate_workloads
else:
    from factor import factor
    from workloads import generate_workloads


def _check(ok, detail):
    if not ok:
        raise AssertionError(detail)


def _optimum(rows, minimum, count):
    """Independent exhaustive oracle. The earliest row can stay unmatched."""
    @lru_cache(None)
    def score(bits):
        if bits.bit_count() < count:
            return 0
        selected = [row for i, row in enumerate(rows) if bits & (1 << i)]
        common = selected[0]
        while len(common) >= minimum:
            if all(x.startswith(common) for x in selected):
                return len(common) * (len(selected) - count + 1)
            common = common[:-1]
        return 0

    @lru_cache(None)
    def best(bits):
        if bits.bit_count() < count:
            return 0
        first = bits & -bits
        rest = bits ^ first
        result = best(rest)
        subset = rest
        while subset:
            result = max(result, score(subset | first) + best(rest ^ subset))
            subset = (subset - 1) & rest
        return result

    return best((1 << len(rows)) - 1)


def _verify(rows, minimum=1, count=2, oracle=True):
    before = tuple(rows)
    groups = factor(rows, min_prefix=minimum, min_count=count)
    _check(tuple(rows) == before, "input changed")
    _check(groups == factor(iter(before), min_prefix=minimum, min_count=count), "iterator mismatch")
    seen = set()
    heads = set()
    score = 0
    last = -1
    for head, indices, tails in groups:
        _check(type(indices) is tuple and type(tails) is tuple, "mutable containers")
        _check(len(indices) == len(tails) > 0 and indices[0] > last, "group order")
        last = indices[0]
        _check(indices == tuple(sorted(indices)), "local order")
        _check(head not in heads and type(head) is type(before[0]), "head")
        heads.add(head)
        if head:
            _check(len(head) >= minimum and len(indices) >= count, (head, indices))
            score += (len(indices) - count + 1) * len(head)
        for i, tail in zip(indices, tails):
            _check(type(i) is int and 0 <= i < len(rows) and i not in seen, ("index", i))
            seen.add(i)
            _check(type(tail) is type(head) and head + tail == before[i], ("round trip", i))
    _check(len(seen) == len(rows), "lost rows")
    if oracle:
        expected = _optimum(before, minimum, count)
        _check(score == expected, (before, minimum, count, groups, score, expected))
    return groups


def _oracle_cases():
    tested = 0
    vocab = ("", "a", "ab", "ax", "abc", "abx")
    for words in combinations_with_replacement(vocab, 5):
        for minimum, count in ((1, 2), (2, 2), (1, 3), (2, 4)):
            _verify(words, minimum, count)
            tested += 1
    rng = Random(42)
    for _ in range(220):
        words = ["".join(rng.choices("aaabé🚲", k=rng.randrange(12)))
                 for _ in range(rng.randrange(1, 9))]
        if rng.randrange(2):
            words = [x.encode() for x in words]
        _verify(words, rng.randrange(1, 6), rng.randrange(2, 5))
        tested += 1
    return tested


def _block_cases():
    # One minimum-prefix block can finish immediately while its neighbor
    # requires a deeper split. The short rows must share one fallback.
    for count in (2, 3, 4):
        rows = ["stable-aa", "xyA" * 4, "s", "stable-ac", "xyB" * 4, "",
                "stable-ab", "xyA" * 4, "xyB" * 4]
        _verify(rows, 2, count)
    _verify(["abcd", "abcdWXYZ1", "abcdWXYZ2"], 4)
    _verify(["a", "b", "cd", "de", "fgh", "ijk"], 2)
    _verify(["same"] * 8, 4, 8)
    for size in (1024, 1025, 1089, 65535, 65537, 131072, 196673):
        for head in (b"x" * size, "🚲" + "a" * (size - 1)):
            a, b = (b"1", b"2") if type(head) is bytes else ("1", "2")
            # The first two distinct rows force an interior mismatch after
            # the known depth. An exact duplicate tests the full-head path.
            groups = _verify([head + a, b, head + b, head + a], 64, oracle=False)
            _check(groups == [(head, (0, 2, 3), (a, b, a)), (b[:0], (1,), (b,))],
                   ("long common prefix", size, type(head)))


def run():
    _check(factor([]) == [], "empty")
    _check(factor([b""]) == [(b"", (0,), (b"",))], "singleton")
    _check(_verify(["abcdef1", "abX", "abcdef2", "abY", "z"], 2) ==
           [("abcdef", (0, 2), ("1", "2")), ("ab", (1, 3), ("X", "Y")), ("", (4,), ("z",))],
           "nested residual group")
    _check(_verify(["abc", "abd", "ax", "ay"], 1) == [("a", (0, 1, 2, 3), ("bc", "bd", "x", "y"))],
           "ties skip the deeper group")
    _verify([b"\0\xffA", b"", b"\0\xffB", b"", b"\0\xffB"])
    _verify(["é🚲\n", "é🚲z", "é🚲\n", "e\u0301🚲z", "\0", ""])
    _verify(["a" * n for n in range(1, 1301)], 1, oracle=False)
    for n in (63, 64, 65, 127, 128, 129, 4095, 65536):
        head = b"q" * n
        groups = _verify([head + b"a", b"", head + b"b", head], 64, oracle=False)
        _check(groups[0][0] == (head if n >= 64 else b""), ("boundary", n))

    source = ["aa", "ab"]
    saved = factor(source, min_prefix=1)
    source.clear()
    _check(saved == [("a", (0, 1), ("a", "b"))], "retained input alias")
    for invalid in ("", "abc", b"", b"x", bytearray(b"x"), [1], ["", b""], [None], None):
        try:
            factor(invalid)
        except TypeError:
            continue
        raise AssertionError(("accepted row type", invalid))
    for opt, value, expected in (("min_prefix", 0, ValueError), ("min_count", 1, ValueError),
                                 ("min_prefix", True, TypeError), ("min_count", 2.0, TypeError)):
        try:
            factor([], **{opt: value})
        except expected:
            continue
        raise AssertionError(("accepted option", opt, value))

    _block_cases()
    cases = _oracle_cases()
    rows = [json.dumps(r["prefix"] + r["suffix"], ensure_ascii=False, separators=(",", ":")).encode()
            for r in generate_workloads(scale=8)]
    groups = _verify(rows, 64, oracle=False)
    raw = sum(map(len, rows))
    stored = sum(len(head) + sum(map(len, tails)) for head, _, tails in groups)
    _check(stored < raw, "no shared payload")
    return {"oracle_cases": cases, "raw_payload_bytes": raw, "factored_payload_bytes": stored}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
