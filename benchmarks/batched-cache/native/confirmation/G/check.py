"""Check the generated order and each result against independent layout rules."""

import random
import re
from textwrap import fill

import cases


def reference_advance(key):
    style, char = key
    if char in " ,":
        width = 256
    elif char in "Iil":
        width = 264
    elif char in "MWmw":
        width = 840
    elif "0" <= char <= "9":
        width = 568
    elif "A" <= char <= "Z":
        width = 680
    elif "a" <= char <= "z":
        width = 520
    else:
        return None
    # One 64th of a pixel corresponds to 16 scaled design units.
    whole, fraction = divmod(width * {"H": 21, "B": 14}[style], 16)
    return whole + int(fraction >= 8)


def board(advance, runs):
    assert len(runs) == 56
    departures, headings = [], []
    for title, detail in zip(runs[::2], runs[1::2]):
        assert all(len(x) == 2 and x[0] == "H" for x in title)
        assert all(len(x) == 2 and x[0] == "B" for x in detail)
        headings.append("".join(x[1] for x in title))
        text = "".join(x[1] for x in detail)
        match = re.fullmatch(r"Bay ([0-9]+), next in ([0-9]+) min", text)
        assert match
        bay, minutes = map(int, match.groups())
        assert 1 <= minutes <= 45
        departures.append((minutes, bay))
    assert departures == sorted(departures)
    assert sorted(bay for _, bay in departures) == list(range(1, 29))
    assert len(set(headings)) == 28
    for style in ("H", "B"):
        for n in range(128):
            key = style + chr(n)
            actual, expected = advance(key), reference_advance(key)
            assert type(actual) is type(expected) and actual == expected
    assert advance("Ha") == 683  # 682.5 rounds up.
    assert all(advance(k) is None for k in ("", "H", "BaB", "Xb", "H\u0100"))


def proofs(wrap, sheets, labels):
    assert len(labels) == 576 and len(sheets) == 32
    assert all(len(group) == 24 for group in sheets)
    first = [key for group in sheets[:24] for key in group]
    assert first == [f"W{i:03d}" for i in range(1, 577)]
    revisited = []
    for wide, narrow in zip(sheets[24::2], sheets[25::2]):
        assert wide in sheets[:24]
        assert narrow == ["N" + x[1:] for x in wide]
        revisited.append(wide[0])
        assert any(wrap(x) != wrap(y) for x, y in zip(wide, narrow))
    assert len(set(revisited)) == 4
    assert all(wrap(k) is None for k in ("", "W000", "N577", "X001", "W0001"))
    for number, text in labels.items():
        assert text.isascii() and text.startswith("Job " + number + " ")
        assert max(map(len, text.split())) <= 22
        for style, columns in (("N", 22), ("W", 32)):
            assert wrap(style + number) == fill(text, width=columns)


def check(seed):
    state = random.getstate()
    streams = list(cases.cases(seed))
    replay = list(cases.cases(seed))
    assert [s[0] for s in streams] == ["g-advances", "g-proofing"]
    assert len(replay) == 2
    labels, _ = cases._inputs(seed)[1]
    for stream, twin in zip(streams, replay):
        assert type(stream) is tuple and len(stream) == 3
        name, evaluate, batches = stream
        assert name == twin[0] and batches == twin[2]
        assert type(batches) is list and all(type(group) is list for group in batches)
        assert len({id(group) for group in batches}) == len(batches)
        keys = [key for group in batches for key in group]
        assert 450 <= len(keys) <= 1800 and all(type(x) is str for x in keys)
        assert len({id(x) for x in keys}) == len(keys)
        results = [evaluate(key) for key in keys]
        if name == "g-advances":
            board(evaluate, batches)
            assert all(type(x) is int for x in results)
            assert results == list(map(reference_advance, keys))
        else:
            proofs(evaluate, batches, labels)
            assert all(type(x) is str for x in results)
            assert results == [fill(labels[k[1:]], width=32 if k[0] == "W" else 22)
                               for k in keys]
        reverse = [twin[1](k) for group in reversed(twin[2]) for k in reversed(group)]
        assert reverse == results[::-1] and batches == twin[2]
    assert random.getstate() == state


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks.")
    for seed in (325741, 918353):
        check(seed)
        print("Layout checks passed for seed", seed)
