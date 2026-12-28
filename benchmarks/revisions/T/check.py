"""Deterministic differential and structural checks."""

from random import Random

from engine import _BLOCK, _WINDOW, _edges, make


class Box(tuple):
    """An immutable, unhashable value or callable with no truth or equality test."""
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("unexpected truth test")

    def __eq__(self, other):
        raise AssertionError("unexpected comparison")

    __ne__ = __eq__

    def __call__(self, *args):
        return self[0](*args)


def _editor():
    scan = Box((lambda data: Box((data,)),))
    merge = Box((lambda a, b: Box((a[0] + b[0],)),))
    return make(scan, merge)


def _check_edges(a, b):
    p, s = _edges(a, b)
    n = min(len(a), len(b))
    assert p >= 0 and s >= 0 and p + s <= n
    assert a[:p] == b[:p] and (p == n or a[p] != b[p])
    assert a[len(a) - s:] == b[len(b) - s:]
    assert p + s == n or a[-1 - s] != b[-1 - s]


def _audit(node, data, leaves):
    left, right, width, height, value = node
    assert width == len(data) and value[0] == data
    if left is None:
        assert right is None and height == 1 and width <= _BLOCK
        if leaves:
            assert max(leaves[-1][2], width) >= _BLOCK // 2
        leaves.append(node)
        return
    assert 0 < left[2] < width and abs(left[3] - right[3]) <= 1
    assert height == 1 + max(left[3], right[3])
    _audit(left, data[:left[2]], leaves)
    _audit(right, data[left[2]:], leaves)


def _toy():
    words = [b""]
    for _ in range(5):
        words = [b""] + [b + w for b in (b"\0", b"\xff") for w in words]
    editor = _editor()
    for a in words:
        for b in words:
            _check_edges(a, b)
            saved = editor.apply(a)
            assert editor.apply(b)[0] == b and saved[0] == a


def _boundaries():
    editor = _editor()
    # A missing count is a valid summary, including inside a larger tree.
    count = lambda data: data.count(b"X") or None
    counts = make(count, lambda a, b: (a or 0) + (b or 0) or None)
    base = bytes(range(256)) * (_BLOCK // 256 * 8)
    docs = [b"", base, b"a" * len(base), b"a" * (len(base) + 1), base]
    for k in (0, _WINDOW, _BLOCK, len(base) // 2, len(base)):
        for at in (k - 1, k, k + 1):
            if 0 <= at <= len(base):
                docs.extend((base[:at], base, base[:at] + b"X" + base[at:],
                             base, base[:at] + b"Y" + base[at + 1:], base))
    prev = b""
    for data in docs:
        _check_edges(prev, data)
        assert editor.apply(data)[0] == data
        assert counts.apply(data) == count(data)
        assert counts.apply(bytes(bytearray(data))) == count(data)
        _audit(editor.root, data, [])
        prev = data

    # Aligned insertion shifts every right leaf. All original leaves survive.
    editor = _editor()
    editor.apply(base)
    before, after = [], []
    _audit(editor.root, base, before)
    at = len(base) // 2
    shifted = base[:at] + b"X" + base[at:]
    editor.apply(shifted)
    _audit(editor.root, shifted, after)
    assert len(after) == len(before) + 1
    del after[len(before) // 2]
    assert all(x is y for x, y in zip(before, after))
    editor.apply(base)
    restored = []
    _audit(editor.root, base, restored)
    assert len(before) == len(restored)
    assert all(x is y for x, y in zip(before, restored))

    # Repeatedly extend opposite ends, crossing the short-leaf threshold.
    data = base
    for _ in range(70):
        data = b"P" * 137 + data
        assert editor.apply(data)[0] == data
        data += b"S" * 193
        assert editor.apply(data)[0] == data
        _audit(editor.root, data, [])


def _revisions(seed):
    rng = Random(seed)
    pool = bytes(int(rng.random() * 256) for _ in range(997)) * 100
    data = pool[:24 * _BLOCK]
    forward = _editor()
    reverse = make(lambda x: x[::-1], lambda a, b: b + a)
    saved = []
    for i in range(550):
        prior = data
        start = int(rng.random() * (len(data) + 1))
        drop = int(rng.random() * (3 * _BLOCK))
        take = int(rng.random() * (3 * _BLOCK))
        if i % 41 == 0 or len(data) > 85000:
            start, drop, take = 0, len(data), int(rng.random() * 60000)
        elif i % 9 == 0:
            start, drop, take = 0, 0, 1
        elif i % 9 == 1:
            start, drop, take = len(data), 0, 1
        elif i % 9 == 2:
            take = 0
        elif i % 9 == 3:
            take = drop = 1
        elif i % 9 == 4:
            take = drop = 0
        offset = int(rng.random() * 997)
        data = prior[:start] + pool[offset:offset + take] + prior[start + drop:]
        _check_edges(prior, data)
        value = forward.apply(data)
        other = reverse.apply(data)
        assert value[0] == data and other == data[::-1]
        _audit(forward.root, data, [])
        if i % 43 == 0:
            saved.append((data, value, other))
    del forward, reverse
    for data, value, other in saved:
        assert value[0] == data and other == data[::-1]


def main():
    _toy()
    _boundaries()
    for seed in (1, 2):
        _revisions(seed)
    print("ok")


if __name__ == "__main__":
    main()
