"""Small, deterministic checks of the gallery proofing example."""

import re

import example
from speedups.accelerator import Accelerator


def plain(value):
    if type(value) is tuple:
        for part in value:
            plain(part)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def compare(payload, expected=None):
    original = repr(payload)
    answer = example.direct(payload)
    plain(answer)
    assert type(answer) is tuple and len(answer) == len(payload[1])
    assert len(repr(answer).encode()) < 1024**2
    assert repr(payload) == original
    if expected is not None:
        same(answer, expected)
    for (panels, _), frame in zip(payload[1], answer):
        assert type(frame) is tuple and len(frame) == len(panels)
        for panel, (key, text, links) in zip(panels, frame):
            assert key == panel and type(text) is str and type(links) is tuple
            for target, (start, end) in links:
                assert type(start) is type(end) is int
                assert 0 <= start < end <= len(text)
                assert text[start:end] == target
    for engine in (
        Accelerator(),
        Accelerator(verify=True),
        Accelerator(strategy="direct"),
        Accelerator(strategy="reuse", capacity=3, verify=True),
    ):
        same(example.integrated(engine, payload), answer)
        assert repr(payload) == original


def hand():
    setup = (
        ("p", ("Hall", "EX-0001")), ("q", ("Hall", "EX-0002")),
        ("Hall", "studio"), ("EX-0001", " Red\tArc "), ("EX-0002", "Café"),
        ("studio/EX-0001", "  See\nEX-0002. See also EX-0002. "),
        ("family/EX-0001", "See EX-0002. See also EX-0002."),
        ("studio/EX-0002", ""), ("family/EX-0002", "Sample"),
    )
    # Switching editions keeps the visible text, but changes future dependencies.
    frames = (
        (("q", "p", "p"), ()),
        (("p", "p"), (("Hall", "family"),)),
        (("p", "p"), (("studio/EX-0001", "Old edition"),)),
        (("p",), (("family/EX-0001", "See EX-00020."),)),
        ((), (("p", ("Hall", "EX-0002")),)),
        (("p", "q"), (("family/EX-0002", "See EX-0001."),)),
        (("p", "q"), (("Hall", "studio"),)),
        (("q",), (("Hall", "studio"),)),
    )
    first = ("p", "EX-0001 · Red Arc\nSee EX-0002. See also EX-0002.",
             (("EX-0002", (22, 29)), ("EX-0002", (40, 47))))
    short = "EX-0002 · Café"
    link = (("EX-0001", (19, 26)),)
    long = short + "\nSee EX-0001."
    expected = (
        (("q", short, ()), first, first),
        (first, first),
        (first, first),
        (("p", "EX-0001 · Red Arc\nSee EX-00020.", ()),),
        (),
        (("p", long, link), ("q", long, link)),
        (("p", short, ()), ("q", short, ())),
        (("q", short, ()),),
    )
    compare((setup, frames), expected)


def generated():
    assert re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    previous = None
    for seed in (1, 2):
        pair = example.inputs(seed)
        assert type(pair) is dict and tuple(pair) == ("local", "turnover")
        assert pair == example.inputs(seed)
        assert pair["local"] != pair["turnover"]
        for name, payload in pair.items():
            if previous is not None:
                assert payload != previous[name]
            plain(payload)
            assert len(repr(payload).encode()) < 250 * 1024
            setup, frames = payload
            assert len(dict(setup)) == len(setup)
            assert 8 <= len(frames) <= 32
            assert 500 <= sum(len(panels) for panels, _ in frames) <= 5000
            compare(payload)
        previous = pair


if __name__ == "__main__":
    hand()
    generated()
