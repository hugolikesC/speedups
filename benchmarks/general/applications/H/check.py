"""Check lexical counts, arbitrary splits and a dashboard receiving complete snapshots."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random


def reference(data):
    # Walk all possible starts, including a tag in an unfinished record.
    lines = picks = rejects = stars = edits = 0
    for i, byte in enumerate(data):
        if byte == 10:
            lines += 1
        elif byte == 9:
            field = data[i+1:i+4]
            picks += field == b"F=P"
            rejects += field == b"F=R"
            stars += field == b"R=5"
            edits += field == b"E=Y"
    return (lines, picks, rejects, stars, edits), data[:3], data[-3:]


def exact(actual, expected):
    assert type(actual) is tuple and actual == expected and len(repr(actual)) <= 8192
    counters, first, last = actual
    assert type(counters) is tuple and len(counters) == 5
    assert all(type(c) is int and c.bit_length() <= 256 for c in counters)
    assert type(first) is bytes and type(last) is bytes


def splits(app, data, triples=False):
    expected = reference(data)
    exact(app.scan(data), expected)
    for i in range(len(data)+1):
        a = app.scan(data[:i])
        exact(app.merge(a, app.scan(data[i:])), expected)
        if triples:
            for j in range(i, len(data)+1):
                b, c = app.scan(data[i:j]), app.scan(data[j:])
                exact(app.merge(app.merge(a, b), c), expected)
                exact(app.merge(a, app.merge(b, c)), expected)


def snapshots(app, frames):
    panel, other = app.special(), app.special()
    assert panel is not other
    saved = []
    expected = [reference(data) for data in frames]
    for i, data in enumerate(frames):
        answer = panel.apply(data)
        exact(answer, expected[i])
        exact(app.scan(data), expected[i])
        exact(other.apply(frames[-1-i]), expected[-1-i])
        saved.append(answer)
    for reply, truth in zip(saved, expected):
        exact(reply, truth)


def edges(app):
    page = 4096
    frames = [b"", b"\tF", b"\tF=", b"\tF=R", b"", b"\n\n"]
    # A change in the following page can alter the preceding page's tally.
    for boundary in (page, 2*page):
        for left in (1, 2, 3):
            for token in (b"\tF=P", b"\tF=R", b"\tR=5", b"\tE=Y"):
                data = b"\xff" * (boundary-left) + token + b"\n\0" * 8
                broken = data[:boundary] + b"?" + data[boundary+1:]
                frames.extend((data, broken, data, data[:boundary+1], data[:boundary]))
                cut = app.merge(app.scan(data[:boundary]), app.scan(data[boundary:]))
                exact(cut, reference(data))
    full = (b"\tR=5\tF=P\n\tE=Y\0\xff\tF=R" * 7000)[:131072]
    assert len(full) == 131072
    frames.extend((full, full[1:], full, full[:page+3], full[:page+2], full[:page-1], b""))
    snapshots(app, frames)


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    spec = spec_from_file_location("gallery", Path(__file__).with_name("workload.py"))
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    previous = None
    for seed in (1, 2):
        jobs = app.cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == app.cases(seed)
        name, frames = next(iter(jobs.items()))
        assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(frames) is tuple and 4 <= len(frames) <= 64
        assert all(type(d) is bytes and len(d) <= 131072 for d in frames)
        total = sum(map(len, frames))
        assert 80000 <= total <= 1600000 and frames[0] == b""
        if previous is not None:
            assert name == previous[0] and frames != previous[1]
        previous = name, frames
        assert all(len(a) == len(b) and sum(x != y for x, y in zip(a, b)) <= 3
                   for a, b in zip(frames[1:], frames[2:]))
        snapshots(app, frames)
        print(seed, len(frames), "snapshots", total, "bytes")
        rng = Random(seed)
        for tag in (b"\tF=P", b"\tF=R", b"\tR=5", b"\tE=Y"):
            splits(app, rng.randbytes(64) + tag + rng.randbytes(73))
        for data in frames:
            i, j = sorted((rng.randrange(len(data)+1), rng.randrange(len(data)+1)))
            a, b, c = app.scan(data[:i]), app.scan(data[i:j]), app.scan(data[j:])
            truth = app.scan(data)
            exact(app.merge(app.merge(a, b), c), truth)
            exact(app.merge(a, app.merge(b, c)), truth)
    for sample in (b"", b"\0", b"\n\tR=5", b"\tF=P\tF=P\tF=R\n\tE=Y\tR=5\tR=5\0\xff\tF="):
        splits(app, sample, True)
    splits(app, bytes(range(256)))
    edges(app)
    print("OK reference, split and merge laws, independent panels and saved replies")


if __name__ == "__main__":
    main()
