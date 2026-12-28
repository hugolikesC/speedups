"""Check the public print proof example with fresh independent calculations."""

from collections import Counter
import re

import example
from speedups.accelerator import Accelerator


def same(a, b):
    assert type(a) is type(b), (a, b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            same(x, y)
    else:
        assert type(a) in (str, bytes, int, bool, type(None))
        assert a == b, (a, b)


def reference(payload):
    (names, k, initial), frames = payload
    state = dict(initial)
    replies = []
    for doc, changes in frames:
        state.update(changes)
        tokens = Counter(re.findall(rb"(?<!\w)[A-Za-z_]\w*", doc, re.ASCII))
        order = sorted(range(len(names)), key=lambda i: (-tokens[names[i].encode()], i))
        cards = []
        for i in order[:k]:
            name = names[i]
            version, pages, paper, duplex, colour = state[name]
            backs = pages // 2 if duplex else 0
            sheets = pages - backs
            pickup = None
            station = "hold-stock"
            if state[paper] >= sheets:
                choices = ("colour",) if colour or paper == "card" else ("mono", "colour")
                station = "hold-press"
                for press in choices:
                    if state[press] is not None:
                        station = press
                        rate = 3 if press == "mono" else 6
                        finish = state[press] + (pages + 10) * rate + 2 * backs
                        pickup = (1 + (finish - 1) // 300) * 5
                        break
            cards.append((name, (version, paper, sheets, station, pickup)))
        replies.append(tuple(cards))
    return tuple(replies)


def compare(payload, expected):
    snapshot = repr(payload)
    assert len(snapshot.encode("ascii")) < 2 * 1024**2
    assert len(repr(expected).encode("ascii")) < 1024**2
    same(example.direct(payload), expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", verify=True),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        same(example.integrated(engine, payload), expected)
        assert repr(payload) == snapshot


def hand_check():
    initial = (("Leaflet", (1, 5, "plain", True, False)),
               ("Map", (3, 10, "coated", True, True)),
               ("Poster", (1, 3, "card", False, False)),
               ("plain", 3), ("coated", 4), ("card", 3),
               ("mono", 250), ("colour", 160))
    a = b"Map Map Leaflet Leaflet 9Poster map Leaflet2"
    b = b"Leaflet Leaflet\xffPoster"
    c = b"9Map Leaflet2 Poster_P Map\x00Poster"
    frames = (
        (a, ()),
        (a, (("coated", 5), ("mono", None))),
        (b"Poster Poster Map", (("colour", None), ("Leaflet", (2, 9, "plain", True, False)))),
        (b, (("colour", 222),)),
        (b, (("plain", 5), ("mono", 236), ("colour", 223))),
        (b"", (("mono", 235),)),
        (c, (("Map", (4, 2, "plain", False, False)), ("mono", 0))),
        (c, (("plain", 1),)),
    )
    payload = (("Leaflet", "Map", "Poster"), 2, initial), frames
    expected = (
        (("Leaflet", (1, "plain", 3, "mono", 5)), ("Map", (3, "coated", 5, "hold-stock", None))),
        (("Leaflet", (1, "plain", 3, "colour", 5)), ("Map", (3, "coated", 5, "colour", 5))),
        (("Poster", (1, "card", 3, "hold-press", None)), ("Map", (3, "coated", 5, "hold-press", None))),
        (("Leaflet", (2, "plain", 5, "hold-stock", None)), ("Poster", (1, "card", 3, "colour", 5))),
        (("Leaflet", (2, "plain", 5, "mono", 10)), ("Poster", (1, "card", 3, "colour", 10))),
        (("Leaflet", (2, "plain", 5, "mono", 5)), ("Map", (3, "coated", 5, "colour", 10))),
        (("Map", (4, "plain", 2, "mono", 5)), ("Poster", (1, "card", 3, "colour", 10))),
        (("Map", (4, "plain", 2, "hold-stock", None)), ("Poster", (1, "card", 3, "colour", 10))),
    )
    same(reference(payload), expected)
    compare(payload, expected)


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    label = example.label()
    assert type(label) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,70}", label)
    hand_check()
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        repeat = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert tuple(cases) == tuple(repeat)
        assert cases["local"] != cases["turnover"]
        for name, payload in cases.items():
            same(payload, repeat[name])
            if previous is not None:
                assert previous[name] != payload
            (names, k, initial), frames = payload
            assert 8 <= len(frames) <= 32
            assert len(set(names)) == len(names) and 1 <= k <= len(names)
            assert all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", s) for s in names)
            assert len(dict(initial)) == len(initial)
            assert all(type(doc) is bytes and type(changes) is tuple for doc, changes in frames)
            assert all(len(dict(changes)) == len(changes) for _, changes in frames)
            size = sum(len(doc) for doc, _ in frames)
            assert 40 * 1024 <= size <= 300 * 1024
            expected = reference(payload)
            compare(payload, expected)
            orders = {tuple(job for job, _ in cards) for cards in expected}
            assert len(orders) > 1
            print(f"seed {seed} {name} - {len(frames)} revisions, "
                  f"{size} document bytes, {len(orders)} job orders")
        previous = cases
    print("PASS")


if __name__ == "__main__":
    main()
