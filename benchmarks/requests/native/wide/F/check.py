"""Synthetic controls for the wide stream validator."""

from validate import validate


def direct(q, read, ask):
    return read(q)


def sample(fn=direct, *, n=1100, count=1100, frames=64, width=30, q=0):
    return (None,) * n, count, fn, [({}, (q,) * width) for _ in range(frames)]


def reject(case, error=ValueError):
    try:
        validate(case)
    except error:
        return
    raise AssertionError("invalid scenario was accepted")


def compare(case, expected):
    rows = validate(case)
    if type(rows) is not list or len(rows) != len(expected):
        raise AssertionError("wrong reply list")
    for row, want in zip(rows, expected):
        if type(row) is not tuple or len(row) != len(want):
            raise AssertionError("wrong reply tuple")
        for got, answer in zip(row, want):
            if type(got) is not type(answer) or got != answer:
                raise AssertionError("wrong scalar answer or type")


class Branch:
    __hash__ = None

    def __call__(self, q, read, ask):
        if q == 2:
            return ask(read(2))
        return read(q)


def transitions():
    lo, hi = -(10**18), 10**18
    text, raw = "💡" * 2048, b"x" * 2048
    initial = (b"x", "x", 0) + (None,) * 1097
    frames = [
        ({1: "y"}, (2, 1, 2)),
        ({0: None, 1: b"y"}, ()),
        ({2: 1}, (2, 0, 2)),
        ({2: 0}, (2,)),
        ({0: lo, 1: hi}, (1, 0, 2)),
        ({0: text, 1: raw}, (2, 1)),
    ]
    frames.extend(({}, (2,) * 32) for _ in range(58))
    expected = [(b"x", "y", b"x"), (), (b"y", None, b"y"), (None,),
                (hi, lo, lo), (text, raw)] + [(text,) * 32] * 58
    case = initial, 1100, Branch(), frames
    saved = [(edits.copy(), requests) for edits, requests in frames]
    compare(case, expected)
    compare(case, expected)
    if frames != saved:
        raise AssertionError("mutated input frames")


def boundaries():
    # 1800 requests, just eight reached pairs. The first edit has no requests.
    case = sample(width=0)
    frames = case[3]
    frames[0] = ({0: 17}, ())
    frames[-8:] = [({}, (0,) * 256) for _ in range(7)] + [({}, (0,) * 8)]
    compare(case, [()] * 56 + [(17,) * 256] * 7 + [(17,) * 8])
    frames[-1] = ({}, (0,) * 7)
    reject(case)
    frames[-1] = ({}, (0,) * 257)
    reject(case)

    case = sample(n=16_384, count=16_384, frames=160, width=125, q=16_383)
    frames = case[3]
    frames[0] = ({16_383: b"end"}, (16_383,) * 125)
    compare(case, [(b"end",) * 125] * 160)
    frames[-1] = ({}, (0,) * 126)
    reject(case)  # 20001 requests.
    for width in (1099, 16_385):
        reject(sample(n=width))
        reject(sample(count=width))
    for length in (63, 161):
        reject(sample(frames=length))


def ladder(q, read, ask):
    if q == 0:
        return 0
    if q == 24:
        return ask(22 + read(1))
    # The last child is shallow. The first child determines height.
    return ask(q - 1) + ask(0) + 1


def depth():
    case = sample(ladder, q=24)
    frames = case[3]
    warm = tuple(range(25))
    frames[0] = ({1: 0}, warm)
    compare(case, [tuple(range(24)) + (22,)] + [(22,) * 30] * 63)
    frames[-1] = ({1: 1}, warm)
    reject(case)  # All children of question 24 already have memo entries.
    frames[-1] = ({1: 1}, (24,))
    reject(case)  # The same 25-call selected path with a cold memo.


def group(q, read, ask):
    if q < 1250:
        return q
    stop = 1249 if read(0) is None else 1250
    return sum(ask(j) for j in range(stop)) + ask(0)


def pairs():
    # 64 * (1 root + 1249 leaves). Repeat hits still work at the limit.
    case = sample(group, count=1251, q=1250)
    compare(case, [(1249 * 1248 // 2,) * 30] * 64)
    frames = case[3]
    frames[-1] = ({0: 1}, (1250,) * 30)
    reject(case)  # Exactly one new leaf in just the last frame.


class Integer(int):
    pass


class Text(str):
    pass


class Blob(bytes):
    pass


class Pair(tuple):
    pass


def malformed():
    case = sample()
    initial, count, fn, frames = case
    reject(list(case), TypeError)
    reject(Pair(case), TypeError)
    reject(case[:3])
    reject((list(initial), count, fn, frames), TypeError)
    reject((initial, Integer(count), fn, frames), TypeError)
    reject((initial, count, fn, tuple(frames)), TypeError)
    reject(sample(None), TypeError)
    for bad in ([{}, ()], Pair(({}, ())), ([], ()), ({}, []), ({}, Pair())):
        reject((initial, count, fn, [bad] + frames[1:]), TypeError)
    reject((initial, count, fn, [(None,)] + frames[1:]))

    for i, error in ((True, TypeError), (Integer(0), TypeError), (-1, ValueError),
                     (1100, ValueError)):
        reject(sample(q=i), error)
        reject((initial, count, fn, [({i: None}, ())] + frames[1:]), error)
        reject(sample(lambda q, read, ask: read(i)), error)
        reject(sample(lambda q, read, ask: ask(i), q=1), error)
    reject(sample(lambda q, read, ask: ask(q), q=1))
    reject(sample(lambda q, read, ask: ask(q + 1), q=1))

    for bad in (True, 1.0, [], Integer(1), Text("x"), Blob(b"x"),
                -(10**18) - 1, 10**18 + 1, "x" * 2049, b"x" * 2049):
        error = ValueError if type(bad) in (int, str, bytes) else TypeError
        reject(((bad,) + initial[1:], count, fn, frames), error)
        reject((initial, count, fn, [({0: bad}, ())] + frames[1:]), error)
        reject(sample(lambda q, read, ask: bad), error)


def swallowed(q, read, ask):
    if q == 0:
        return False  # Invalid child answer.
    try:
        return ask(0) if q == 1 else read(-1)
    except (TypeError, ValueError):
        return None


if __name__ == "__main__":
    transitions()
    boundaries()
    depth()
    pairs()
    malformed()
    reject(sample(swallowed, q=1))
    reject(sample(swallowed, q=2))
    reject(sample(lambda q, read, ask: 1 // 0))
    print("OK. Wide replies, bounds, depth, reached pairs and failures checked.")
