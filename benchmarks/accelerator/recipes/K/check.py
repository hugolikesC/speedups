"""Check complete proof cards and character ranges against fresh evaluation."""

import re

import example
from speedups.accelerator import Accelerator


def same(got, expected):
    assert type(got) is type(expected), (type(got), type(expected))
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            same(a, b)
    else:
        assert type(got) in (str, bytes, int, bool, type(None))
        assert got == expected, (got, expected)


def check(payload, hand=None):
    saved = repr(payload)
    size = len(saved.encode("utf-8"))
    assert size < 2 * 1024 * 1024
    initial, frames = payload
    assert 8 <= len(frames) <= 32
    assert len(dict(initial)) == len(initial)
    direct = example.direct(payload)
    assert type(direct) is tuple and len(direct) == len(frames)
    output_size = len(repr(direct).encode("utf-8"))
    assert output_size < 1024 * 1024
    if hand is not None:
        same(direct, hand)
    total = matches = 0
    for (changes, queue), rows in zip(frames, direct):
        assert len(dict(changes)) == len(changes)
        assert tuple(row[0] for row in rows) == queue
        total += len(rows)
        for _, summary, links in rows:
            stop = 0
            for start, end, first, last in links:
                assert 0 <= stop <= start < end <= len(summary)
                assert summary[start].lower() == "p"
                assert 1 <= first <= last
                stop = end
                matches += 1

    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True),
                   Accelerator(capacity=0, verify=True)):
        same(example.integrated(engine, payload), direct)
        assert repr(payload) == saved
    return total, matches, size, output_size


def hand_check():
    initial = (
        ("board", "review"), ("review_Q", 2), ("press_Q", None),
        ("Q_v1", (8, "Matt", (("proof", False, "Cut p. 2."),
                              ("press", False, "Run P.1.")))),
        ("Q_v2", (8, "Matt", (("proof", False, "Check  p.\t3 and pp. 5–6."),
                              ("press", True, "Skip p. 2.")))),
    )
    frames = (
        ((), ("Q", "Q")),
        ((("board", "press"),), ("Q",)),
        ((("Q_v2", (8, "Matt", ())),), ("Q",)),
        ((("press_Q", 1),), ("Q",)),
        ((("Q_v1", (8, "Matt", (("press", True, "Run P.1."),))),), ("Q",)),
        ((("Q_v3", (8, "Matt", (("proof", False, "app. 2; p. 4"),))),
          ("review_Q", 3)), ("Q",)),
        ((("board", "review"),), ()),
        ((), ("Q",)),
    )
    first = ("Q", "v2 | 8 pages | Matt\n• Check p. 3 and pp. 5–6.",
             ((28, 32, 3, 3), (37, 44, 5, 6)))
    pending = ("Q", "Awaiting approval", ())
    released = ("Q", "v1 | 8 pages | Matt\n• Run P.1.", ((26, 29, 1, 1),))
    clear = ("Q", "v1 | 8 pages | Matt\nNo open notes", ())
    final = ("Q", "v3 | 8 pages | Matt\n• app. 2; p. 4", ((30, 34, 4, 4),))
    expected = ((first, first), (pending,), (pending,), (released,),
                (clear,), (clear,), (), (final,))
    check((initial, frames), expected)


def main():
    text = example.label()
    assert type(text) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", text)
    hand_check()
    older = None
    print("seed stream    cards  links  input bytes  reply bytes")
    for seed in (1, 2):
        samples = example.inputs(seed)
        assert type(samples) is dict and tuple(samples) == ("local", "turnover")
        again = example.inputs(seed)
        assert samples["local"] != samples["turnover"]
        for name, payload in samples.items():
            same(payload, again[name])
            if older is not None:
                assert payload != older[name]
            count, links, size, returned = check(payload)
            assert 500 <= count <= 5000
            print(f"{seed:4} {name:8} {count:6} {links:6} {size:12} {returned:12}")
        older = samples


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
