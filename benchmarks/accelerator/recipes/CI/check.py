"""Validate the calendar and compare all paths to a rule-based ordering."""

import re

import example
from speedups.accelerator import Accelerator


def same(got, expected):
    assert type(got) is type(expected)
    if type(got) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            same(a, b)
    else:
        assert type(got) in (int, str, bytes, bool, type(None))
        assert got == expected, (got, expected)


def ordering(game):
    i, _, _, old_slot, old_venue, slot, venue, phase, home, away = game
    margin = abs(home - away)
    if phase == "live":
        return 0, margin, slot, i
    if phase == "scheduled":
        changed = (slot, venue) != (old_slot, old_venue)
        return (1 if changed else 2), slot, 0, i
    return 3, -slot, margin, i


def oracle(payload):
    (k, opening), frames = payload
    current = list(opening)
    out = []
    for batch in frames:
        for row in batch:
            current[row[0]] = row
        out.append(tuple(sorted(current, key=ordering)[:k]))
    return tuple(out)


def validate(payload):
    same(payload, payload)
    assert type(payload) is tuple and len(payload) == 2
    setup, frames = payload
    assert type(setup) is tuple and type(frames) is tuple and 8 <= len(frames) <= 32
    k, opening = setup
    assert type(opening) is tuple and type(k) is int and 1 <= k <= len(opening)
    assert tuple(row[0] for row in opening) == tuple(range(len(opening)))
    assert len(repr(payload).encode("utf-8")) < 2 * 1024**2
    current = list(opening)
    keys = {}
    for batch in (opening,) + frames:
        assert type(batch) is tuple and len({row[0] for row in batch}) == len(batch)
        for game in batch:
            assert type(game) is tuple and len(game) == 10
            assert all(type(x) is int for x in game[:7] + game[8:])
            i, h, a, published, ground, slot, venue, phase, left, right = game
            assert 0 <= i < len(opening) and game[:5] == opening[i][:5]
            assert h != a and 0 <= published <= 99 and 0 <= slot <= 99
            assert ground > 0 and venue > 0 and 0 <= left <= 99 and 0 <= right <= 99
            assert type(phase) is str and phase in ("scheduled", "live", "final")
            key = example._key(game)
            value = example._priority(game)
            assert type(value) is int and keys.setdefault(key, value) == value
            current[i] = game
        assert len({(row[5], row[6]) for row in current}) == len(opening)


def compare(payload, engines, saved, known=None):
    validate(payload)
    before = repr(payload)
    expected = oracle(payload)
    if known is not None:
        same(expected, known)
    assert len(repr(expected).encode("utf-8")) < 1024**2
    direct = example.direct(payload)
    same(direct, expected)
    saved.append((direct, expected))
    for engine in engines:
        answer = example.integrated(engine, payload)
        same(answer, expected)
        saved.append((answer, expected))
    assert repr(payload) == before


def hand(engines, saved):
    a = (0, 1, 2, 0, 1, 0, 1, "scheduled", 0, 0)
    b = (1, 3, 4, 0, 2, 0, 2, "scheduled", 0, 0)
    c = (2, 5, 6, 1, 1, 1, 1, "scheduled", 0, 0)
    d = (3, 7, 8, 1, 2, 1, 2, "scheduled", 0, 0)
    moved_c = c[:6] + (2, "scheduled", 0, 0)
    moved_d = d[:6] + (1, "scheduled", 0, 0)
    new_c = c[:6] + (3, "scheduled", 0, 0)
    new_d = d[:6] + (4, "scheduled", 0, 0)
    a1, b1 = a[:7] + ("live", 1, 0), b[:7] + ("live", 2, 1)
    a2, b2 = a[:7] + ("live", 2, 1), b[:7] + ("live", 2, 2)
    b3 = b[:7] + ("live", 3, 3)
    af, bf = a[:7] + ("final", 3, 1), b[:7] + ("final", 3, 3)
    cl, dl = new_c[:7] + ("live", 0, 1), new_d[:7] + ("live", 0, 0)
    cf, df = new_c[:7] + ("final", 0, 2), new_d[:7] + ("final", 1, 1)
    setup = (3, (a, b, c, d))
    frames = ((), (moved_d, moved_c), (new_c, new_d), (b1, a1), (a2, b2),
              (b3,), (af, bf), (cl, dl), (cf, df))
    known = ((a, b, c), (moved_c, moved_d, a), (new_c, new_d, a), (a1, b1, new_c),
             (b2, a2, new_c), (b3, a2, new_c), (new_c, new_d, bf), (dl, cl, bf), (df, cf, bf))
    compare((setup, frames), engines, saved, known)
    compare(((4, setup[1]), frames[1:]), engines, saved)


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", label)
    engines = (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True),
               Accelerator(strategy="reuse", verify=True))
    saved = []
    hand(engines, saved)
    previous = {}
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed) and cases["local"] != cases["turnover"]
        for name, payload in cases.items():
            if name in previous:
                assert payload[0] != previous[name][0] and payload[1] != previous[name][1]
            previous[name] = payload
            (_, opening), frames = payload
            pairs = {tuple(sorted(row[1:3])) for row in opening}
            assert len(pairs) == 496 == len(opening)
            records = len(opening) + sum(map(len, frames))
            assert 500 <= records <= 5000
            compare(payload, engines, saved)
            print(seed, name, "frames", len(frames), "records", records,
                  "input bytes", len(repr(payload)), "output bytes", len(repr(saved[-1][0])))
    for actual, expected in saved:
        same(actual, expected)
    print("ok", len(saved), "retained results")


if __name__ == "__main__":
    main()
