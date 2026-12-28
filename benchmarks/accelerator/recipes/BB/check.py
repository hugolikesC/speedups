"""Validate complete print jobs against independent wrapping and ordering."""

import re

import example
from speedups.accelerator import Accelerator


def _greedy(text):
    lines = []
    for word in text.split():
        if lines and len(lines[-1]) + 1 + len(word) <= 24:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return tuple(lines)


def _oracle(payload):
    assert type(payload) is tuple and len(payload) == 2
    stands, frames = payload
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    n = len(frames[0])
    assert type(stands) is int and 1 <= stands <= n
    jobs = {}
    answers = []
    for batch in frames:
        assert type(batch) is tuple
        touched = set()
        for row in batch:
            assert type(row) is tuple and len(row) == 4
            pos, height, title, text = row
            assert type(pos) is int and 0 <= pos < n and pos not in touched
            touched.add(pos)
            assert type(height) is int and height > 0
            assert type(title) is str and title.isascii() and 0 < len(title) <= 24
            assert type(text) is str and text.isascii() and text
            assert text == " ".join(text.split())
            assert all(len(word) <= 24 for word in text.split())
            lines = _greedy(text)
            jobs[pos] = (pos, len(lines) + 1 - height, title, lines)
        assert len(jobs) == n
        ordered = sorted(jobs.values(), key=lambda job: (-job[1], job[0]))
        answers.append(tuple(ordered[:stands]))
    return tuple(answers)


def _compare(reply, expected):
    assert type(reply) is tuple
    assert len(repr(reply).encode("ascii")) < 1024 ** 2
    assert reply == expected
    for batch in reply:
        assert type(batch) is tuple
        for job in batch:
            assert type(job) is tuple
            pos, shortage, title, lines = job
            assert type(pos) is type(shortage) is int
            assert type(title) is str and type(lines) is tuple
            assert all(type(line) is str for line in lines)


def _check(payload, hand=None):
    original = repr(payload).encode("ascii")
    assert len(original) < 2 * 1024 ** 2
    expected = _oracle(payload)
    if hand is not None:
        assert expected == hand
    _compare(example.direct(payload), expected)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        _compare(example.integrated(engine, payload), expected)
    assert repr(payload).encode("ascii") == original


def _hand():
    full = "Look for the yellow gate"
    short = "Meet at noon"
    notice = full + " now"
    long = full + " " + notice
    frames = (
        ((2, 2, "Birch", short), (1, 2, "Tulip", notice),
         (0, 2, "Rose", notice), (3, 4, "Iris", notice)),
        ((1, 2, "Lily", notice), (2, 2, "Poppy", notice)),
        ((3, 2, "Iris", notice), (0, 4, "Rose", notice)),
        ((2, 3, "Poppy", full), (1, 4, "Lily", notice)),
        (),
        ((3, 4, "Iris", short),),
        ((2, 2, "Poppy", long),),
        ((0, 2, "Rose", short), (1, 2, "Lily", full)),
    )
    two = (full, "now")
    rose = (0, 1, "Rose", two)
    lily = (1, 1, "Lily", two)
    spare = (0, -1, "Rose", two)
    iris = (3, 1, "Iris", two)
    poppy = (2, 2, "Poppy", (full, full, "now"))
    expected = (
        (rose, (1, 1, "Tulip", two)),
        (rose, lily),
        (lily, (2, 1, "Poppy", two)),
        (iris, spare),
        (iris, spare),
        (spare, (1, -1, "Lily", two)),
        (poppy, spare),
        (poppy, (0, 0, "Rose", (short,))),
    )
    _check((2, frames), expected)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    _hand()
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for kind, payload in streams.items():
            assert previous is None or previous[kind] != payload
            assert 500 <= sum(map(len, payload[1])) <= 5000
            _check(payload)
        previous = streams


if __name__ == "__main__":
    main()
