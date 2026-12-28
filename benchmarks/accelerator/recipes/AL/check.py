"""Check complete proofing lists and platform and route edits in all modes."""

import example
from speedups.accelerator import Accelerator


def hand_case():
    # Two distinct station records initially have the same public caption.
    names = (b"OAK", b"RIVER", b"CEDAR PARK", b"FOREST BRIDGE", b"FOREST BRIDGE")
    bays = (b"1", b"2B")
    routes = ((0, None), (1, 2), (2, 3), (3, 1), (2, None))
    trips = ((480, 0, 0), (481, 1, 1), (482, 2, 0), (483, 3, 0), (484, 4, 1))
    empty = ((), (), (), ())
    frames = (
        empty,
        ((), (), ((2, (2, 4)),), ()),
        (((3, b"FORD"),), ((0, b"1A"),), (), ()),
        (((4, b"FORD"),), (), (), ()),
        ((), (), ((1, (0, None)),), ((4, (490, 2, 0)),)),
        (((3, None), (4, None)), (), (), ()),
        ((), (), (), ((4, (482, 2, 0)),)),
        empty,
    )
    # Initial widths are 62, 155, 194, 164 and 107. Required moves are
    # 0, 4, 9, 5 and 0. The first of the two fitting signs wins the tie.
    a = (0, b"08:00 OAK P1")
    b = (1, b"08:01 RIVER VIA CEDAR PARK P2B")
    c = (2, b"08:02 CEDAR PARK VIA FOREST BRIDGE P1")
    d = (3, b"08:03 FOREST BRIDGE VIA RIVER P1")
    a1 = (0, b"08:00 OAK P1A")
    b1 = (1, b"08:01 OAK P2B")
    c1 = (2, b"08:02 CEDAR PARK VIA FOREST BRIDGE P1A")
    c2 = (2, b"08:02 CEDAR PARK VIA FORD P1A")
    d1 = (3, b"08:03 FORD VIA RIVER P1A")
    d2 = (3, b"08:03 FOREST BRIDGE VIA RIVER P1A")
    e1 = (4, b"08:10 CEDAR PARK VIA FORD P1A")
    e2 = (4, b"08:10 CEDAR PARK VIA FOREST BRIDGE P1A")
    e3 = (4, b"08:02 CEDAR PARK VIA FOREST BRIDGE P1A")
    wanted = ((c, d, b, a), (c, d, b, a), (c1, b, a1, d1), (b, c2, a1, d1),
              (c2, e1, a1, b1), (c1, e2, d2, a1), (c1, e3, d2, a1), (c1, e3, d2, a1))
    return ((names, bays, routes, trips), frames), wanted


def immutable(x):
    if type(x) is tuple:
        return all(immutable(v) for v in x)
    return type(x) in (int, bool, str, bytes, type(None))


def check_result(result, n, size):
    assert type(result) is tuple and len(result) == n
    assert len(repr(result).encode("utf-8")) < 2**20
    for group in result:
        assert type(group) is tuple and len(group) == 4
        seen = set()
        for record in group:
            assert type(record) is tuple and len(record) == 2
            i, caption = record
            assert type(i) is int and 0 <= i < size and i not in seen
            assert type(caption) is bytes and caption.isascii() and caption
            seen.add(i)


def test(payload, engines, wanted=None):
    assert immutable(payload)
    setup, frames = payload
    n = len(setup[3])
    assert 8 <= len(frames) <= 32
    text = repr(payload)
    assert len(text.encode("utf-8")) < 2 * 2**20
    if wanted is None:
        assert 500 <= n * len(frames) <= 5000
    expected = example.direct(payload)
    check_result(expected, len(frames), n)
    if wanted is not None:
        assert expected == wanted, (expected, wanted)
    for engine in engines:
        got = example.integrated(engine, payload)
        check_result(got, len(frames), n)
        assert got == expected
    assert repr(payload) == text
    return len(text), len(set(expected))


def main():
    title = example.label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 70
    assert all(c.isalnum() or c in " -" for c in title)
    engines = (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True))
    payload, wanted = hand_case()
    test(payload, engines, wanted)
    previous = None
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed) and jobs["local"] != jobs["turnover"]
        for name, payload in jobs.items():
            if previous is not None:
                assert payload != previous[name]
            size, distinct = test(payload, engines)
            print(seed, name, size, "input repr bytes,", distinct, "distinct review lists")
        assert jobs == example.inputs(seed)
        previous = jobs
    print("Complete direct and integrated answers agree in all four modes.")


if __name__ == "__main__":
    main()
