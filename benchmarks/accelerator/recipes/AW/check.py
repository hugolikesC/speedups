"""Small deterministic end-to-end checks for the garden print planner."""

from speedups.accelerator import Accelerator
import example


def size(value):
    def plain(item):
        if type(item) is tuple:
            for part in item:
                plain(part)
        else:
            assert type(item) in (int, str, bytes, bool, type(None))

    plain(value)
    return len(repr(value).encode("utf-8"))


def same(actual, wanted):
    assert type(actual) is type(wanted)
    if type(wanted) is tuple:
        assert len(actual) == len(wanted)
        for a, b in zip(actual, wanted):
            same(a, b)
    else:
        assert actual == wanted, (actual, wanted)


def compare(payload, expected):
    reference = example.direct(payload)
    same(reference, expected)
    assert size(reference) < 1024 * 1024
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        same(example.integrated(engine, payload), reference)
    return size(reference)


def hand_check():
    setup = (("Sun Row", "Red Sky", "Tall Red Rose"), ("Ivy", "Elm", "Pots", "Oak"),
             (0, 1, 2, 0), 2)
    frames = (
        ((), (), ()),
        ((), (), ((0, 1),)),
        (((0, "Garden Arch"),), (), ()),
        (((1, "Across the Western Courtyard"),), (), ()),
        ((), ((2, "Golden Climbing Roses"),), ()),
        (((0, "Bay"),), ((3, "Red"),), ((2, 0),)),
    )
    ivy = (0, "Sun\nRow\nIvy", 10, 7)
    moved = (0, "Red\nSky\nIvy", 10, 7)
    elm = (1, "Red\nSky\nElm", 10, 7)
    pots = (2, "Tall\nRed Rose\nPots", 20, 6)
    oak = (3, "Garden\nArch\nOak", 20, 6)
    wide = (0, "Across the\nWestern Courtyard\nIvy", 40, 5)
    red = (3, "Bay\nRed", 10, 7)
    compare((setup, frames), ((ivy, elm), (moved, elm), (moved, elm),
                              (pots, oak), (oak, wide), (red, wide)))


def oracle(payload):
    # Try every legal heading break and every panel size in ascending order.
    (headers, names, paths, k), frames = payload
    headers, names, paths = (dict(enumerate(t)) for t in (headers, names, paths))
    results = []
    for a, b, c in frames:
        headers.update(a)
        names.update(b)
        paths.update(c)
        rows = []
        for bay in range(len(names)):
            text = headers[paths[bay]]
            options = [(text[:j], text[j + 1:]) for j, ch in enumerate(text) if ch == " "]
            heading = min(options, key=lambda p: max(len(p[0]), len(p[1])), default=(text,))
            lines = heading + (names[bay],)
            panel = next(w for w in range(10, 151, 10)
                         if all(len(line) * 2 <= w - 4 for line in lines))
            count = len(range(panel + 20, 151, 20))
            rows.append((bay, "\n".join(lines), panel, count))
        rows.sort(key=lambda row: (-row[3], row[0]))
        results.append(tuple(rows[:k]))
    return tuple(results)


def main():
    hand_check()
    label = example.label()
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 70
    assert all(ch.isalnum() or ch in " -" for ch in label)
    seen = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        for name, payload in streams.items():
            assert payload not in seen
            seen.add(payload)
            nbytes = size(payload)
            assert nbytes < 2 * 1024 * 1024
            assert 8 <= len(payload[1]) <= 32
            reply = compare(payload, oracle(payload))
            print(seed, name, "input bytes", nbytes, "reply bytes", reply)
    print("Passed hand case and all four streams in all four configurations")


if __name__ == "__main__":
    main()
