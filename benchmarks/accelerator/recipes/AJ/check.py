"""Check complete sign sets against a line-by-line interpretation."""

import re

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for item in value:
            immutable(item)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected, (actual, expected)


def oracle(payload):
    setup, frames = payload
    assert 8 <= len(frames) <= 32
    docs = [doc for doc, _ in setup]
    rosters = [list(stops) for _, stops in setup]
    answers = []
    for route, start, stop, replacement, changes in frames:
        assert type(route) is type(start) is type(stop) is int
        assert 0 <= route < len(docs) and type(replacement) is bytes
        assert 0 <= start <= stop <= len(docs[route])
        buf = bytearray(docs[route])
        buf[start:stop] = replacement
        docs[route] = bytes(buf)
        for station, record in changes:
            assert type(station) is int and 0 <= station < len(rosters[route])
            rosters[route][station] = record

        frame = []
        for doc, stops in zip(docs, rosters):
            assert type(doc) is bytes
            lines = doc.split(b'\n')
            pending = lines.pop()
            assert len(lines) < 65536
            for label, local, express in stops:
                assert type(label) is str and type(local) is type(express) is int
                assert local in (1, 2) and express in (0, 1, 2)
                for platform in (1, 2):
                    prefixes = tuple(tag for tag, track in ((b'L ', local), (b'E ', express))
                                     if track == platform)
                    count = sum(line.startswith(prefixes) for line in lines)
                    frame.append((label, platform, count, pending.startswith(prefixes)))
        answers.append(tuple(frame))
    return tuple(answers)


def verify(title, payload, hand=None):
    immutable(payload)
    snapshot = repr(payload)
    assert len(snapshot.encode('utf8')) < 2 * 1024**2
    expected = oracle(payload)
    if hand is not None:
        exact(expected, hand)
    result = example.direct(payload)
    exact(result, expected)
    immutable(result)
    assert len(repr(result).encode('utf8')) < 1024**2
    saved = [result]
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        reply = example.integrated(engine, payload)
        exact(reply, expected)
        saved.append(reply)
    assert snapshot == repr(payload)
    for reply in saved:
        exact(reply, expected)
    changed = sum(a != b for a, b in zip(result, result[1:]))
    print(title, "frames", len(result), "cards", sum(map(len, result)),
          "changed frames", changed, "input repr", len(snapshot), "reply repr", len(repr(result)))
    return result


def hand_example():
    setup = ((b"L a\nE b", (("Gate", 1, 2), ("Mill", 1, 0))),)
    frames = (
        (0, 7, 7, b"", ()),
        (0, 7, 7, b"\n", ()),
        (0, 2, 3, b"A", ((0, ("Gate", 2, 1)),)),
        (0, 0, 0, b"#", ()),
        (0, 0, 1, b"", ((1, ("Yard", 1, 1)),)),
        (0, 3, 4, b"", ()),
        (0, 3, 3, b"\n", ()),
        (0, 0, 8, b"", ()),
    )

    def row(second, a, b, c, draft=False):
        return (("Gate", 1, a, False), ("Gate", 2, b, draft),
                (second, 1, c, False), (second, 2, 0, False))

    # The platform swap in frame three is invisible until a local is canceled.
    hand = (row("Mill", 1, 0, 1, True), row("Mill", 1, 1, 1), row("Mill", 1, 1, 1),
            row("Mill", 1, 0, 0), row("Yard", 1, 1, 2), row("Yard", 0, 1, 1),
            row("Yard", 1, 1, 2), row("Yard", 0, 0, 0))
    verify("hand", (setup, frames), hand)


def boundary_example():
    notes = (b"Line note L local\nExpress notice E special\n" * 60)
    n = len(notes)
    setup = ((notes + b"L", (("Hill", 2, 2),)),)
    frames = (
        (0, n + 1, n + 1, b" ", ()),
        (0, n + 2, n + 2, b"late\n", ()),
        (0, n - 1, n, b"", ()),
        (0, n - 1, n - 1, b"\n", ()),
        (0, n, n + 1, b"E", ()),
        (0, n + 1, n + 2, b"X", ()),
        (0, n + 1, n + 2, b" ", ()),
        (0, n + 6, n + 7, b"", ()),
    )
    verify("boundaries", (setup, frames))


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    hand_example()
    boundary_example()
    first = {}
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        exact(tuple(cases.items()), tuple(example.inputs(seed).items()))
        assert cases["local"] != cases["turnover"]
        for kind, payload in cases.items():
            replies = verify(f"{seed} {kind}", payload)
            assert len(set(replies)) > 1
            if seed == 1:
                first[kind] = payload, replies
            else:
                old, answers = first[kind]
                assert old != payload and answers != replies
    print("PASS line oracle, direct path, four accelerator settings and exact nested types")


if __name__ == "__main__":
    main()
