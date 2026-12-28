"""Bounded checks of proof reduction, version labels and stable ticket order."""

from itertools import product

import example
from speedups.accelerator import Accelerator


def _same(got, want):
    assert type(got) is type(want)
    if type(got) is tuple:
        assert len(got) == len(want)
        for a, b in zip(got, want):
            _same(a, b)
    else:
        assert type(got) in (int, str, bytes, type(None)) and got == want


def _splits():
    for length in range(5):
        for tiles in product(b".KSX", repeat=length):
            proof = bytes(tiles)
            expected = (length, sum(c in b"KX" for c in tiles),
                        sum(c in b"SX" for c in tiles), tiles.count(ord("X")))
            _same(example._scan(proof), expected)
            for cut in range(length + 1):
                a, b = example._scan(proof[:cut]), example._scan(proof[cut:])
                _same(example._merge(a, b), expected)


def _hand():
    releases = (("A", 1, b"K..."), ("B", 1, b"K.S."),
                ("C", 1, b"X..."), ("D", 1, b"KKK."))
    queue = ((101, "A", None, 40, 60), (102, "B", None, 40, 60),
             (103, "A", "B", 40, 65), (104, "C", None, 80, 65),
             (105, "D", None, 40, 60))
    copies = tuple((i, "A", None, 40, 60) for i in (41, 19, 22, 2))
    frames = ((releases, queue), ((("A", 2, b".K.."),), queue),
              ((), queue[::-1]), ((("A", 3, b"XXX."),), queue),
              ((("B", 2, b".K.."),), queue), ((("C", 2, b"KKK."),), queue),
              ((("D", 2, b".K.."),), queue), ((), queue[::-1]), ((), copies))

    # Initial latest starts are 55, 50, 48, 47 and 51. The five-minute
    # slots are 11, 10, 9, 9 and 10. Reversing the trays breaks both ties.
    a = (101, ("A", 3), None, 40, 60)
    b = (102, ("B", 1), None, 40, 60)
    c = (104, ("C", 1), None, 80, 65)
    d = (105, ("D", 1), None, 40, 60)
    ab = (103, ("A", 3), ("B", 2), 40, 65)
    answers = (
        ((103, ("A", 1), ("B", 1), 40, 65), c, b),
        ((103, ("A", 2), ("B", 1), 40, 65), c, b),
        (c, (103, ("A", 2), ("B", 1), 40, 65), d),
        ((103, ("A", 3), ("B", 1), 40, 65), a, c),
        (ab, a, c), (ab, a, d),
        (ab, a, (102, ("B", 2), None, 40, 60)),
        (ab, a, (105, ("D", 2), None, 40, 60)),
        tuple((i, ("A", 3), None, 40, 60) for i in (41, 19, 22)),
    )
    return frames, answers


def _reference(frames):
    # Count occupied tiles plus a second impression wherever inks overlap.
    files = {}
    answers = []
    revised = changed = 0
    for frame in frames:
        assert type(frame) is tuple
        updates, queue = frame
        assert type(updates) is type(queue) is tuple
        assert all(type(item) is tuple for item in updates + queue)
        assert len(queue) >= 3 and len({u[0] for u in updates}) == len(updates)
        for name, version, proof in updates:
            assert type(name) is str and name and type(version) is int
            assert name not in files or files[name][0] < version
            assert type(proof) is bytes and set(proof) <= set(b".KSX")
            area = len(proof) - proof.count(b".") + proof.count(b"X")
            plates = int(b"K" in proof or b"X" in proof) + int(b"S" in proof or b"X" in proof)
            delay = 6 * int(b"X" in proof) + 4 * int(area > len(proof) // 2)
            if name in files:
                revised += 1
                changed += int(files[name][1:] != (plates, delay))
            files[name] = version, plates, delay
        ranked = []
        for i, (number, face, reverse, sheets, due) in enumerate(queue):
            assert type(number) is type(sheets) is type(due) is int and sheets > 0
            assert type(face) is str and (reverse is None or type(reverse) is str)
            sides = (face,) if reverse is None else (face, reverse)
            latest = due - 2 * (len(sides) - 1)
            for side in sides:
                _, plates, delay = files[side]
                latest -= plates * (4 - (-sheets // 40)) + delay
            tags = [(s, files[s][0]) for s in sides]
            ticket = (number, tags[0], tags[1] if reverse is not None else None, sheets, due)
            ranked.append((latest // 5, i, ticket))
        answers.append(tuple(t for _, _, t in sorted(ranked)[:3]))
    return tuple(answers), revised, changed


def _check(frames, expected=None):
    before = repr(frames)
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    assert len(before.encode()) < 2 * 1024 * 1024
    reference, revised, changed = _reference(frames)
    if expected is not None:
        _same(reference, expected)
    direct = example.direct(frames)
    _same(direct, reference)
    assert len(repr(direct).encode()) < 1024 * 1024
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True),
                   Accelerator(strategy="reuse", verify=True)):
        _same(example.integrated(engine, frames), direct)
    assert repr(frames) == before
    return revised, changed


def main():
    label = example.label()
    assert type(label) is str and 1 <= len(label) <= 70 and label.isascii()
    assert all(c.isalnum() or c in " -" for c in label)
    _splits()
    _check(*_hand())
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed) and streams["local"] != streams["turnover"]
        for name, frames in streams.items():
            assert previous is None or frames != previous[name]
            size = sum(len(p) for updates, _ in frames for _, _, p in updates)
            jobs = sum(len(queue) for _, queue in frames)
            assert 40 * 1024 <= size <= 300 * 1024 and 500 <= jobs <= 5000
            assert len(repr(frames).encode()) < 250 * 1024
            revised, changed = _check(frames)
            print(f"Passed seed {seed} {name} with {size} proof bytes, {jobs} tickets "
                  f"and {changed} plan changes in {revised} revisions")
        previous = streams


if __name__ == "__main__":
    main()
