"""Check the pinned source pane, its request graph and its direct evaluator."""

from itertools import permutations
from pathlib import Path
import sys

if __name__ == "__main__" and sys.flags.isolated:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from project import cases, special


def _reference(x, count, compute, requests):
    memo, depth = {}, {}

    def read(i):
        assert type(i) is int and 0 <= i < len(x)
        return x[i]

    def visit(q):
        assert type(q) is int and 0 <= q < count
        if q in memo:
            return memo[q]
        height = 1

        def ask(p):
            nonlocal height
            assert type(p) is int and 0 <= p < q
            answer = visit(p)
            # The descendant path still counts on a memo hit.
            height = max(height, 1 + depth[p])
            return answer

        result = compute(q, read, ask)
        assert type(result) is int and 0 <= result <= 10**18
        assert height <= 24
        memo[q], depth[q] = result, height
        return result

    answers = tuple(map(visit, requests))
    return answers, len(memo), max(depth.values(), default=0)


def _equal(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))


def _valid(v):
    return v is None or (type(v) is int and 0 <= v <= 10**18)


def _replay(initial, count, compute, pages):
    whole = special(initial, count, compute)
    split = special(initial, count, compute)
    assert whole is not split
    x, saved, edits = list(initial), [], {}
    reached = longest = 0
    for changes, requests in pages:
        assert type(changes) is dict and type(requests) is tuple and len(requests) <= 256
        for k, v in changes.items():
            assert type(k) is int and 0 <= k < len(x) and _valid(v)
            x[k] = v
        expected, distinct, depth = _reference(x, count, compute, requests)
        reached += distinct
        longest = max(longest, depth)

        edits.update(changes)
        answer = whole.apply(edits, requests)
        assert tuple(edits.items()) == tuple(changes.items())
        _equal(answer, expected)
        saved.append((answer, expected))
        # The other instance sees the same updates on a split or empty page.
        cut = len(requests) // 2
        _equal(split.apply(edits, requests[:cut]), expected[:cut])
        edits.clear()
        _equal(split.apply(edits, requests[cut:]), expected[cut:])
        _equal(whole.apply({}, requests[-2:]), expected[-2:])
    for answer, expected in saved:
        _equal(answer, expected)
    return reached, longest


def _other_pages(initial, count, compute):
    n = count // 4
    # A 17-column line with continuation indent capped at three wraps to
    # four code rows at width seven. Its nine excess columns add one row.
    x = list(initial)
    x[0], x[n], x[2 * n] = 17, 4, 1
    x[3 * n:3 * n + 3] = [7, 8, 1]
    first = (0, n, 2 * n, 3 * n)
    wanted = (4, 9, 5, 5)
    _equal(_reference(x, count, compute, first)[0], wanted)
    _equal(special(tuple(x), count, compute).apply({}, first), wanted)

    # Hide warnings, change suppression and thresholds without drawing,
    # then re-enable them. Mix files and edit a previously unwrapped line.
    last = len(x) - 3
    mixed = (count - 1, *first, n - 1, 3 * n, count - 1)
    pages = [
        ({}, mixed),
        ({3 * n + 2: 0, last: None}, mixed),
        ({2 * n: 0, 3 * n + 1: 3}, ()),
        ({0: 31, n: 12, 2 * n - 1: 8, n - 1: 35}, ()),
        ({last: 1, 3 * n + 2: 1}, mixed),
        ({2 * n: 1, 3 * n: None, 3 * n - 1: 1}, mixed[::-1]),
        ({2 * n: 1, 3 * n: 5, last + 1: 0}, mixed),
        ({3 * n + 1: 31, 2 * n: 0, 0: 32}, first * 2),
    ]
    # Visit every possible question, including all file boundaries.
    for end in range(count, 0, -241):
        pages.append(({}, tuple(range(end - 1, max(0, end - 241) - 1, -1))))
    _replay(tuple(x), count, compute, pages)


def _mask_orders(initial, count, compute):
    # Isolate three lines at the start of the second file. The first
    # query builds a valid zero mask. All edit orders must agree.
    n, i = count // 4, 370
    x = list(initial)
    x[i:i + 3] = [4, 5, 7]
    x[2 * n:3 * n] = [0] * n
    flag, controls = 2 * n + i, 3 * n + 3
    x[flag + 1] = 1
    x[controls:controls + 3] = [None, 5, 1]
    prefix = tuple(3 * n + i + j for j in range(3))
    changes = {i: 6, flag: 1, controls + 1: 4, flag + 2: 0}
    for order in permutations(changes.items()):
        pane = special(tuple(x), count, compute)
        _equal(pane.apply({}, prefix), (1, 2, 3))
        _equal(pane.apply({flag + 2: 1}, prefix), (1, 2, 4))
        _equal(pane.apply(dict(order), prefix), (2, 4, 5))
        _equal(pane.apply({controls + 2: 0, flag + 1: 0, flag + 2: 1}, ()), ())
        _equal(pane.apply({controls + 2: 1}, prefix), (2, 3, 5))


def main():
    if not __debug__:
        raise RuntimeError("run this check with assertions enabled")
    data = cases(1)
    assert list(data) == ["source-review-pane"]
    initial, count, compute, pages = data["source-review-pane"]
    assert type(initial) is tuple and 1100 <= len(initial) <= 16384 and all(map(_valid, initial))
    assert type(count) is int and 1100 <= count <= 16384 and 64 <= len(pages) <= 160
    total = sum(len(qs) for _, qs in pages)
    assert 1800 <= total <= 20000
    again = cases(1)["source-review-pane"]
    assert (initial, count, pages) == (again[0], again[1], again[3])
    reached, depth = _replay(initial, count, compute, pages)
    assert reached <= 80000
    _other_pages(initial, count, compute)
    _mask_orders(initial, count, compute)
    print(f"OK {len(initial)} inputs, {count} questions, {len(pages)} frames, "
          f"{total} requests, {reached} reached pairs, depth {depth}")


if __name__ == "__main__":
    main()
