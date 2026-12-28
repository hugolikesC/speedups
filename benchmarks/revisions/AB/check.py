"""Standalone checks for whole-document and positional scanning."""

from random import Random

from controls import Positional, Whole


class Calls(list):
    """An unhashable callback with a valid constant None summary."""

    def __call__(self, *args):
        self.append(args)
        return None


def check_calls(control):
    scan, merge = Calls(), Calls()
    engine = control(scan, merge)
    a, b = b"a" * 4096, b"b" * 4096
    c = a[:-1] + b"c"
    tail = b"\x00\xff"
    # Each row gives the snapshot and the exact positional misses.
    for data, misses in [
        (a + b + tail, [a, b, tail]),
        (a + b + tail, []),
        (c + b + tail, [c]),
        (b + c + tail, [b, c]),
        (b + b + tail, [b]),
        (b + b + tail[:1], [tail[:1]]),
        (b + b + tail, [tail]),
        (b[:-1], [b[:-1]]),
        (b + b, [b, b]),
        (b + b + tail[:1], [tail[:1]]),
        (b"", [b""]),
        (b"", [b""]),
        (b + b + tail, [b, b, tail]),
    ]:
        scan.clear()
        merge.clear()
        assert engine.apply(data) is None
        expected = [data] if control is Whole else misses
        assert scan == [(block,) for block in expected]
        merges = 0 if control is Whole else max(0, (len(data) - 1) // 4096)
        assert merge == [(None, None)] * merges


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("summary tested for truth")

    def __eq__(self, other):
        raise AssertionError("summaries compared")

    __ne__ = __eq__


def revisions(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    data = bytes(range(256)) * 49
    for length in (0, 1, 4095, 4096, 4097, 8192, len(data)):
        yield data[:length]
    yield b"!" + data
    yield data
    for _ in range(32):
        start = draw(len(data) + 1)
        stop = start + draw(100)
        patch = bytes(draw(256) for _ in range(draw(100)))
        data = data[:start] + patch + data[stop:]
        yield data
        yield bytes(bytearray(data))
    yield bytes(draw(256) for _ in range(16384))
    yield b""


def check_answers(control, seed):
    def scan(data):
        return Opaque((data,))

    forward = control(scan, lambda a, b: scan(a[0] + b[0]))
    reverse = control(lambda data: scan(data[::-1]), lambda a, b: scan(b[0] + a[0]))
    saved = []
    for data in revisions(seed):
        for engine, expected in ((forward, data), (reverse, data[::-1])):
            answer = engine.apply(data)
            assert answer[0] == expected
            saved.append((answer, expected))
    del engine, forward, reverse
    for answer, expected in saved:
        assert answer[0] == expected


def main():
    for control in (Whole, Positional):
        check_calls(control)
        for seed in (1, 2):
            check_answers(control, seed)
    print("Whole and Positional checks passed")


if __name__ == "__main__":
    main()
