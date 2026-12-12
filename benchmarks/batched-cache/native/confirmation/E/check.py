"""Check ordering and every answer against independent calculations."""
from bisect import bisect_left
from hashlib import sha256
from itertools import accumulate
import json

import cases


def _queue(seed, batches):
    cues, order = cases._playlist_data(seed)
    assert sorted(order) == list(range(45)) and len(batches) == 90
    lengths = [end - start for start, end in cues]
    assert all(120000 <= ms <= 360000 for ms in lengths)
    assert any(ms % 1000 == 500 for ms in lengths)
    expected = {}
    for i, ms in enumerate(lengths):
        whole, fraction = divmod(ms, 1000)
        expected["track/%03d" % i] = whole + int(fraction >= 500)

    # Find the last visible row by searching cumulative endpoints.
    loop = order * 3
    ends = list(accumulate((lengths[t] for t in loop), initial=0))
    for i, row in enumerate(batches):
        stop = bisect_left(ends, ends[i + 1] + 1800000)
        visible = loop[max(0, i - 2):stop] + (loop[i],)
        assert row == ["track/%03d" % t for t in visible]
        assert row.count(row[-1]) == 2
    return expected


def _directory(seed, batches):
    albums = cases._album_data(seed)
    assert len(albums) == 600 and len(batches) == 25
    assert all(len(row) == 24 for row in batches)
    by_title = sorted((name, i) for i, (name, _) in enumerate(albums))
    assert [k for row in batches for k in row] == ["album/%04d" % i for _, i in by_title]

    translations = str.maketrans({"&": "&amp;", "<": "&lt;", ">": "&gt;",
                                  '"': "&quot;", "'": "&#x27;"})
    expected = {}
    for i, (name, records) in enumerate(albums):
        key = "album/%04d" % i
        tracks = [(s, t) for s, t, enabled in records if enabled]
        if not tracks:
            expected[key] = None
            continue
        runtime = sum(t for _, t in tracks)
        count = "1 track" if len(tracks) == 1 else "%d tracks" % len(tracks)
        clock = "%d:%02d" % (runtime // 60, runtime % 60)
        titles = [s.translate(translations) for s, _ in tracks[:3]]
        expected[key] = ("<article><h2>%s</h2><p>%s · %s</p><ol><li>%s</li></ol></article>"
                         % (name.translate(translations), count, clock, "</li><li>".join(titles)))
    assert None in expected.values()
    return expected


def check(seed):
    streams = list(cases.cases(seed))
    assert [s[0] for s in streams] == ["e-queue-seconds", "e-album-cards"]
    manifest = []
    for stream, reference in zip(streams, (_queue, _directory)):
        assert type(stream) is tuple
        name, evaluate, batches = stream
        assert type(batches) is list and all(type(row) is list for row in batches)
        assert len({id(row) for row in batches}) == len(batches)
        ids = [key for row in batches for key in row]
        assert all(type(key) is str for key in ids) and 450 <= len(ids) <= 1800
        expected = reference(seed, batches)
        assert set(ids) == expected.keys()
        values = [evaluate(q) for q in ids]
        for q, value in zip(reversed(ids), reversed(values)):
            assert type(value) is type(expected[q]) and value == expected[q]
            assert evaluate(q) == value
        manifest.append((name, batches, values))
    raw = json.dumps(manifest, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return sha256(raw).hexdigest()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for verification")
    for seed, digest in (
        (325741, "6adc02e2789892b882199b7758483d67debf768d6934b144066354da21766b88"),
        (918353, "434040ed498dde8eef5c6d52412d4e50a333c5b18d429303f94f442a72034892"),
    ):
        assert check(seed) == digest, "changed requests or answers"
        print("Verified both music views for seed", seed)
