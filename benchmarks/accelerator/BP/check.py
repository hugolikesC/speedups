"""Independent page placements, full direct replay and a boundary reuse check."""

import workload


def schema():
    limits = {"captions": (0, 1)}
    for name in ("fine", "body", "large"):
        limits[name+"_pitch"] = (5, 9)
        limits[name+"_leading"] = (10, 18)
        limits[name+"_gap"] = (0, 12)
    for j in range(12):
        limits[f"intro{j}"] = (0, 648)
        limits[f"photo{j}"] = (72, 336)
        limits[f"width{j}"] = (144, 432)
        limits[f"style{j}"] = (0, 3)
    return limits


def pairs(records, limits):
    assert type(records) is tuple
    seen = set()
    for pair in records:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and key.isascii() and 1 <= len(key) <= 32
        assert all(c.isalnum() or c == "_" for c in key)
        assert key in limits and key not in seen
        seen.add(key)
        low, high = limits[key]
        assert type(value) is int and low <= value <= high and abs(value) < 2**63


def independent(item, values):
    j, length = divmod(item, 256)
    panel = values[f"photo{j}"]
    face = values[f"style{j}"]
    if face and values["captions"] and length:
        name = ("fine", "body", "large")[face-1]
        cells = values[f"width{j}"] // values[name+"_pitch"]
        panel += values[name+"_gap"]
        for _ in range(0, length, cells):
            panel += values[name+"_leading"]
    assert panel <= 648
    bottom = values[f"intro{j}"] + panel
    page = 2*j + (1 if bottom <= 648 else 2)
    return 1296*j + bottom, page


def boundary(j, values, previous):
    """Use only the observed boundary reads and a two-valued monotonicity promise."""
    first = 2*j + 1

    def probe(count):
        trace = {}

        def read(name):
            trace[name] = values[name]
            return trace[name]

        result = workload.post(workload.score(256*j + count, read))
        assert result in (first, first+1)
        return result, trace

    if previous is not None:
        cut, watched = previous
        if all(values[name] == old for name, old in watched.items()):
            return previous
        # If the boundary survived the edit, retain its new read set.
        left = probe(cut-1) if cut else (first, {})
        right = probe(cut) if cut < 256 else (first+1, {})
        if left[0] == first and right[0] == first+1:
            return cut, left[1] | right[1]

    lo, hi = 0, 256
    left_reads, right_reads = {}, {}
    while lo < hi:
        mid = (lo + hi) // 2
        page, reads = probe(mid)
        if page == first:
            lo, left_reads = mid + 1, reads
        else:
            hi, right_reads = mid, reads
    return lo, left_reads | right_reads


def verify(payload, exhaustive=False):
    assert type(payload) is tuple and len(payload) == 2
    rendered = repr(payload).encode("ascii")
    assert len(rendered) <= 2**20
    initial, frames = payload
    limits = schema()
    pairs(initial, limits)
    values = dict(initial)
    assert 1 <= len(initial) <= 128 and values.keys() == limits.keys()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    expected = []
    prior = [None] * 12
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        pairs(changes, limits)
        values.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(type(i) is int and 0 <= i < 12*256 for i in items)
        total += len(items)
        for j in range(12):
            prior[j] = boundary(j, values, prior[j])
        if exhaustive:
            for item in range(12*256):
                j, length = divmod(item, 256)
                predicted = 2*j + (1 if length < prior[j][0] else 2)
                assert independent(item, values)[1] == predicted
        answers = []
        for item in items:
            score = workload.score(item, values.__getitem__)
            page = workload.post(score)
            assert type(score) is int and abs(score) < 2**63
            assert type(page) is int and abs(page) < 2**63
            assert (score, page) == independent(item, values)
            j, length = divmod(item, 256)
            assert page == 2*j + (1 if length < prior[j][0] else 2)
            answers.append(page)
        expected.append(tuple(answers))
    assert 1024 <= total <= 24000
    actual = workload.special(payload)
    assert type(actual) is tuple and len(actual) == len(frames)
    for result, wanted in zip(actual, expected):
        assert type(result) is tuple and all(type(v) is int and abs(v) < 2**63 for v in result)
        assert result == wanted
    assert len(repr(actual).encode("ascii")) <= 2**20
    assert repr(payload).encode("ascii") == rendered
    return actual, tuple(expected)


def example():
    values = {key: lo for key, (lo, _) in schema().items()}
    values.update(captions=1, body_pitch=7, body_leading=14, body_gap=12,
                  large_pitch=9, large_leading=18, large_gap=12)
    for j in range(4):
        values.update({f"intro{j}": 400, f"photo{j}": 180,
                       f"width{j}": 210, f"style{j}": 2})
    values.update(intro1=500, style2=0, intro3=468)
    items = (0, 120, 121, 255, 256, 767, 769, 768)
    edits = ((), (("captions", 0),), (("width0", 144), ("body_leading", 18)),
             (("captions", 1),), (("style0", 0),),
             (("intro0", 648), ("photo0", 336), ("style0", 3)), (("intro0", 0),), ())
    frames = tuple((batch, (items if j < 7 else items[::-1])*16) for j, batch in enumerate(edits))
    hand = ((1, 1, 2, 2, 4, 5, 8, 7), (1, 1, 1, 1, 4, 5, 7, 7),
            (1, 1, 1, 1, 4, 5, 7, 7), (1, 2, 2, 2, 4, 5, 8, 7),
            (1, 1, 1, 1, 4, 5, 8, 7), (2, 2, 2, 2, 4, 5, 8, 7),
            (1, 1, 1, 1, 4, 5, 8, 7), (7, 8, 5, 4, 1, 1, 1, 1))
    actual, _ = verify((tuple(values.items()), frames), exhaustive=True)
    assert actual == tuple(row*16 for row in hand)


def main():
    name = workload.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    saved = []
    previous = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed) and workload.label() == name
        for kind, payload in cases.items():
            if kind in previous:
                assert previous[kind] != payload and previous[kind][1] != payload[1]
            previous[kind] = payload
            actual, expected = verify(payload)
            saved.append((actual, expected))
            print(seed, kind, len(actual), "frames,", sum(map(len, actual)), "items")
    example()
    for actual, expected in saved:
        assert actual == expected
    print("Direct, independent, boundary and specialist pages agree. Saved replies intact.")


if __name__ == "__main__":
    main()
