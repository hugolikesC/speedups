"""Check complete editorial queues against hand results and fresh wrapping."""

import re
from textwrap import TextWrapper

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for item in value:
            immutable(item)
    else:
        assert type(value) in (int, str, bytes, bool, type(None))


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected, (actual, expected)


def reference(payload):
    setup, frames = payload
    catalogue, styles, slots = (dict(enumerate(rows)) for rows in setup)
    wrapper = TextWrapper(width=32, break_long_words=False, break_on_hyphens=False)
    result = []
    for revised, policies, moved, walk in frames:
        catalogue.update(revised)
        styles.update(policies)
        slots.update(moved)
        choices = []
        for position, slot in enumerate(walk):
            exhibit, gallery, local = slots[slot]
            heading, brief, detail = catalogue[exhibit]
            if local is None:
                words = [brief]
                if styles[gallery] == 1 and detail is not None:
                    words.append(detail)
                body = " ".join(words)
            else:
                body = local
            hidden = len(" ".join(wrapper.wrap(body)[4:]).split())
            choices.append((-hidden, position, slot, heading + "\n" + body))
        result.append(tuple((slot, text) for _, _, slot, text in sorted(choices)[:4]))
    return tuple(result)


def hand():
    # Each long word fills one whole line. Every appended word is hidden.
    full = " ".join(c * 32 for c in "ABCD")
    exhibits = (("Quay", full, None), ("Bridge", full, "red ink"),
                ("Ferry", full, "a blue sky"))
    slots = ((0, 0, None), (0, 1, None), (1, 0, None), (1, 1, None),
             (2, 0, full + " dock"), (2, 1, None))
    walk = (1, 0, 4, 3, 2, 5)
    back = (3, 5, 4, 2, 1, 0)
    frames = (
        ((), (), (), walk),
        ((), ((0, 1),), (), walk),
        (((0, ("Quay", full, "blue ink and water")),), (), (), walk),
        ((), ((1, 0),), ((4, (2, 1, None)),), walk),
        ((), ((0, 0),), (), back),
        ((), (), ((3, (1, 1, full + " pier")),), back),
        ((), ((1, 1),), (), back),
        (((1, ("Arch", full, "red ink")),), (), (), back),
    )
    a = "Quay\n" + full
    b = "Bridge\n" + full
    c = "Ferry\n" + full
    a4, b2, c3 = a + " blue ink and water", b + " red ink", c + " a blue sky"
    expected = (
        ((5, c3), (3, b2), (4, c + " dock"), (1, a)),
        ((5, c3), (3, b2), (2, b2), (4, c + " dock")),
        ((1, a4), (0, a4), (5, c3), (3, b2)),
        ((0, a4), (2, b2), (1, a), (4, c)),
        ((3, b), (5, c), (4, c), (2, b)),
        ((3, b + " pier"), (5, c), (4, c), (2, b)),
        ((1, a4), (5, c3), (4, c3), (3, b + " pier")),
        ((1, a4), (5, c3), (4, c3), (3, "Arch\n" + full + " pier")),
    )
    return ((exhibits, (0, 1), slots), frames), expected


def check(payload, engines, hand_answer=None):
    immutable(payload)
    original = repr(payload)
    size = len(original.encode("utf-8"))
    assert size < 2 * 1024 * 1024
    assert 8 <= len(payload[1]) <= 32
    assert all(len(frame[3]) >= 4 for frame in payload[1])
    expected = reference(payload)
    if hand_answer is not None:
        same(expected, hand_answer)
    immutable(expected)
    assert len(repr(expected).encode("utf-8")) < 1024 * 1024
    baseline = example.direct(payload)
    same(baseline, expected)
    held = []
    for engine in engines:
        result = example.integrated(engine, payload)
        same(result, expected)
        held.append(result)
    same(baseline, expected)
    for earlier in held:
        same(earlier, expected)
    assert repr(payload) == original
    return size


def main():
    engines = (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True))
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    small, wanted = hand()
    check(small, engines, wanted)
    previous = None
    for seed in (1, 2):
        jobs = example.inputs(seed)
        again = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert type(again) is dict and tuple(again) == tuple(jobs)
        for kind, payload in jobs.items():
            same(payload, again[kind])
            if previous is not None:
                assert previous[kind] != payload
            items = sum(len(frame[3]) for frame in payload[1])
            assert 500 <= items <= 5000
            size = check(payload, engines)
            print(seed, kind, "display requests", items, "input bytes", size)
        previous = jobs
    print("All checks passed")


if __name__ == "__main__":
    main()
