"""Check complete orders in each accelerator mode."""

import re

from speedups.accelerator import Accelerator
import example


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for got, want in zip(actual, expected):
            exact(got, want)
    else:
        assert type(actual) in (int, bool, bytes, str, type(None))
        assert actual == expected


def compare(payload, expected):
    assert len(repr(expected).encode()) < 1024**2
    assert type(expected) is tuple and len(expected) == len(payload[1])
    for line in expected:
        assert type(line) is tuple
        assert tuple(map(type, line)) == (int, int, int, bool)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        exact(example.integrated(engine, payload), expected)


def hand_check():
    plans = (b"", b"A", b"AAA", b"AABAA", b"AABBAA", b"AABAAA", b"AABCAA", b"AAAA",
             b"ABABABABBB", b"ABCABCABC", b"A" * 18, b"A" * 18, b"")
    wanted = (
        (0, 0, 0, False), (1, 1, 2, True), (1, 1, 4, True),
        (2, 1, 7, True), (2, 1, 8, True), (2, 1, 8, True), (3, 1, 9, True),
        (1, 1, 5, True), (8, 1, 18, True), (9, 2, 18, False),
        (1, 1, 19, False), (1, 1, 19, False), (0, 0, 0, False),
    )
    payload = ((18, 1), plans)
    exact(example.direct(payload), wanted)
    compare(payload, wanted)


def main():
    assert re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    hand_check()
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        again = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases["local"] != cases["turnover"]
        assert tuple(again) == tuple(cases)
        for name, payload in cases.items():
            exact(payload, again[name])
            if previous is not None:
                assert payload != previous[name]
            assert len(repr(payload).encode()) < 250 * 1024
            supplies, drafts = payload
            assert tuple(map(type, supplies)) == (int, int)
            assert 8 <= len(drafts) <= 32
            assert all(type(p) is bytes and set(p) <= set(b"ABCDEFGH") for p in drafts)
            assert 40 * 1024 <= sum(map(len, drafts)) <= 300 * 1024
            expected = example.direct(payload)
            compare(payload, expected)
            exact(example.direct(payload), expected)
            exact(payload, again[name])
        previous = cases


if __name__ == "__main__":
    main()
