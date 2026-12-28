"""Independent line parsing, sheet arithmetic and public integration checks."""

import re

import example
from speedups.accelerator import Accelerator


def _immutable(x):
    if type(x) is tuple:
        for part in x:
            _immutable(part)
    else:
        assert type(x) in (str, bytes, int, bool, type(None))


def _same(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _same(a, b)
    else:
        assert actual == expected, (actual, expected)


def _pages(data):
    return sum(line[:8] == b"%%Page: " for line in data.split(b"\n"))


def _reference(payload):
    (proofs, settings), frames = payload
    docs, policy = dict(proofs), dict(settings)
    assert len(docs) == len(proofs) and docs.keys().isdisjoint(policy)
    pages = {code: _pages(data) for code, data in proofs}
    replies = []
    for name, first, last, text, changes, tickets in frames:
        assert type(first) is type(last) is int and type(text) is bytes
        assert 0 <= first <= last <= len(docs[name])
        buf = bytearray(docs[name])
        buf[first:last] = text
        docs[name] = bytes(buf)
        pages[name] = _pages(docs[name])
        for field, value in changes:
            assert field in policy and type(value) is int and value >= 0
            policy[field] = value
        plans = []
        for code, copies, style in tickets:
            assert type(copies) is int and copies > 0
            count = pages[code]
            if not count:
                plans.append(("empty", 0, 0))
                continue
            if style == "booklet" and count > 4 * policy["fold_limit"]:
                plans.append(("review", 0, 0))
                continue
            if style == "duplex" and count == 1:
                style = "single"
            slots = {"single": 1, "duplex": 2, "booklet": 4}[style]
            full, leftover = divmod(count, slots)
            stock = (full + int(leftover != 0)) * copies + policy[style + "_spare"]
            plans.append((style, stock, (-count % slots) * copies))
        replies.append((name, pages[name], tuple(plans)))
    return tuple(replies)


def _check(payload, hand=None):
    _immutable(payload)
    before = repr(payload)
    assert len(before.encode("ascii")) < 2**21
    assert 8 <= len(payload[1]) <= 32
    expected = _reference(payload)
    if hand is not None:
        _same(expected, hand)
    _immutable(expected)
    assert len(repr(expected).encode("ascii")) < 2**20
    results = [example.direct(payload)]
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        results.append(example.integrated(engine, payload))
    for result in results:
        _same(result, expected)
    assert repr(payload) == before
    return len(before), len(repr(expected))


def _hand():
    a = b"%%Page: front\n# %%Page: back\nbody %%Page: sample\n"
    b = b"%%Page: A\n%%Page: B\n%%Page: C\n%%Page: D\n%%Page: E\n"
    settings = (("fold_limit", 1), ("single_spare", 1),
                ("duplex_spare", 2), ("booklet_spare", 3))
    tickets = (("A", 3, "duplex"), ("B", 2, "booklet"), ("A", 1, "single"),
               ("A", 3, "duplex"))
    frames = (
        ("A", 14, 16, b"", (), tickets),
        ("A", 14, 14, b"# ", (("fold_limit", 2),), tickets),
        ("B", 9, 10, b"", (("duplex_spare", 5),), tickets),
        ("A", 0, len(a), b"", (), tickets),
        ("A", 0, 0, b"%%Pa", (), tickets),
        ("A", 4, 4, b"ge: one\n", (), tickets),
        ("A", 12, 12, b"%%Page: two\n", (), tickets),
        ("A", 24, 24, b"%%Page: three\n", (), tickets),
    )
    single = ("single", 4, 0)
    blank = ("empty", 0, 0)
    book = ("booklet", 5, 0)
    hand = (
        ("A", 2, (("duplex", 5, 0), ("review", 0, 0), ("single", 3, 0), ("duplex", 5, 0))),
        ("A", 1, (single, ("booklet", 7, 6), ("single", 2, 0), single)),
        ("B", 4, (single, book, ("single", 2, 0), single)),
        ("A", 0, (blank, book, blank, blank)),
        ("A", 0, (blank, book, blank, blank)),
        ("A", 1, (single, book, ("single", 2, 0), single)),
        ("A", 2, (("duplex", 8, 0), book, ("single", 3, 0), ("duplex", 8, 0))),
        ("A", 3, (("duplex", 11, 3), book, ("single", 4, 0), ("duplex", 11, 3))),
    )
    setup = ((("A", a), ("B", b)), settings)
    _check((setup, frames), hand)


def _seams():
    # Break and rejoin a marker at every byte, with text on both sides.
    text = b"Catalogue note with %%Page: inside a line\r\n" * 60
    start = b"%%Page: cover\n" + text
    proof = start + b"%%Page: leaf\n" + text
    settings = (("fold_limit", 2), ("single_spare", 1),
                ("duplex_spare", 2), ("booklet_spare", 3))
    tickets = (("X", 2, "duplex"), ("X", 4, "booklet"))
    frames = []
    for i in range(len(b"%%Page: ")):
        at = len(start) + i
        frames.append(("X", at, at, b"x", (), tickets))
        frames.append(("X", at, at + 1, b"", (), tickets))
    # No orders are visible during this revision. Its policy change still
    # applies when the tickets return with a no-op edit, then the cover returns.
    frames.append(("X", 0, 0, b" ", (("single_spare", 5),), ()))
    frames.append(("X", 1, 1, b"", (), tickets))
    frames.append(("X", 0, 1, b"", (), tickets[::-1]))
    setup = ((("X", proof),), settings)
    _check((setup, tuple(frames)))


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch("[a-zA-Z0-9 -]{1,70}", name)
    _hand()
    _seams()
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        assert cases["local"] != cases["turnover"]
        for key, payload in cases.items():
            if previous is not None:
                assert payload[0] != previous[key][0] and payload[1] != previous[key][1]
            sizes = _check(payload)
            (proofs, _), frames = payload
            size = sum(len(doc) for _, doc in proofs) + sum(len(f[3]) for f in frames)
            tickets = sum(len(f[5]) for f in frames)
            print(seed, key, "document bytes", size, "tickets", tickets, "repr sizes", sizes)
        previous = cases
    print("OK  hand example, marker seams and both streams in four modes")


if __name__ == "__main__":
    main()
