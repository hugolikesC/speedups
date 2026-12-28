"""Check proof routing, exact byte splices and public strategy agreement."""

from itertools import product
import re

import example
from speedups.accelerator import Accelerator


def check_windows(frames):
    engine = Accelerator()
    previous = {}
    outside = 0
    for job, _, data in frames:
        if job in previous:
            old = previous[job]
            a, b, p, q = engine.bounds(old, data)
            assert 0 <= a <= b <= len(old) and 0 <= p <= q <= len(data)
            assert a == p and old[:a] == data[:p] and old[b:] == data[q:]
            assert old[:a] + data[p:q] + old[b:] == data
            # Neither the common prefix nor the disjoint suffix can grow.
            assert a == min(len(old), len(data)) or old[a] != data[p]
            assert a == b or p == q or old[b - 1] != data[q - 1]
            outside += p + len(data) - q
        previous[job] = data
    return outside


def check_result(result, frames, expected=None):
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode("utf-8")) < 2**20
    for row, frame in zip(result, frames):
        assert type(row) is tuple and len(row) == 4 and row[:2] == frame[:2]
        assert all(type(x) is int for x in row[:3]) and row[2] >= 0
        assert type(row[3]) is str
    if expected is not None:
        assert result == expected


def exercise(frames, hand=None):
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 3
        assert type(frame[0]) is int and type(frame[1]) is int and type(frame[2]) is bytes
    saved = repr(frames)
    assert len(saved.encode("utf-8")) < 2**21
    outside = check_windows(frames)
    fresh = example.direct(frames)
    check_result(fresh, frames, hand)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="direct", verify=True), Accelerator(strategy="reuse"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, frames)
        check_result(result, frames, fresh)
    assert repr(frames) == saved
    return outside


def hand_case():
    # Removing one separator creates an opener. Removing another closes it.
    frames = (
        (31, 1, b"card [x[check]x]"), (82, 1, b""),
        (31, 2, b"card [[check]x]"), (82, 2, b"a[[fold]][[ink]]"),
        (31, 3, b"card [[check]]"), (82, 3, b"a[[fold]][[ink]"),
        (31, 4, b"card [[check]]"), (82, 4, b"a[[fold]] [ink]"),
        (31, 5, b"card [check]]"), (82, 5, b"[[nest [[x]] end]"),
        (31, 6, b""), (82, 6, b"caf\xc3\xa9[[tint]]\0["),
        (31, 7, b"[["), (82, 7, b"plain ]]["),
        (31, 8, b"[[]]"), (82, 8, b"[[one]][[two]][["),
    )
    expected = (
        (31, 1, 0, "make proof"), (82, 1, 0, "await copy"),
        (31, 2, 1, "repair markup"), (82, 2, 2, "resolve notes"),
        (31, 3, 1, "resolve notes"), (82, 3, 2, "repair markup"),
        (31, 4, 1, "resolve notes"), (82, 4, 1, "resolve notes"),
        (31, 5, 0, "make proof"), (82, 5, 1, "resolve notes"),
        (31, 6, 0, "await copy"), (82, 6, 1, "resolve notes"),
        (31, 7, 1, "repair markup"), (82, 7, 0, "make proof"),
        (31, 8, 1, "resolve notes"), (82, 8, 3, "repair markup"),
    )
    exercise(frames, expected)


def short_cases():
    # Check overlapping delimiters against an independent non-greedy parser.
    note = re.compile(rb"\[\[.*?(\]\]|\Z)", re.DOTALL)
    words = [bytes(t) for n in range(5) for t in product(b"[x]", repeat=n)]
    for offset in range(0, len(words), 11):
        frames = tuple((3, i + 1, w) for i, w in enumerate(words[offset:offset + 11]))
        expected = []
        for job, version, data in frames:
            ends = note.findall(data)
            action = ("await copy" if not data else "make proof" if not ends else
                      "resolve notes" if ends[-1] else "repair markup")
            expected.append((job, version, len(ends), action))
        exercise(frames, tuple(expected))


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch("[a-zA-Z0-9 -]{1,70}", label)
    hand_case()
    short_cases()
    earlier = {}
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed) and cases["local"] != cases["turnover"]
        for name, frames in cases.items():
            assert frames != earlier.get(name)
            assert len(repr(frames).encode("utf-8")) < 250 * 1024
            earlier[name] = frames
            outside = exercise(frames)
            total = sum(len(data) for _, _, data in frames)
            assert 40 * 1024 <= total <= 300 * 1024
            print(seed, name, len(frames), "snapshots", total, "bytes", outside, "outside edits")
    assert example.label() == label


if __name__ == "__main__":
    main()
