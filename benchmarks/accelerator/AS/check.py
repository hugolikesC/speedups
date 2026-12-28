"""Fresh evaluation and a full stable ranking for each canvas preview."""

import re

import workload


def _integer(x):
    return type(x) is int and abs(x) < 2 ** 63


def _fields(entries):
    assert type(entries) is tuple and len(entries) <= 128
    values = {}
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch("[A-Za-z0-9_]{1,32}", key)
        assert key not in values and _integer(value)
        if key.startswith("parent_"):
            assert -1 <= value <= 3
        else:
            assert 0 <= value <= 255
        values[key] = value
    return values


def _gain(state, layer, brush):
    """The same fixed-point arithmetic using a remainder test for rounding."""
    def compose(a, b):
        q, r = divmod(a * b, 255)
        return q + (r >= 128)

    alpha = state[f"opacity_{layer}"]
    parent = state[f"parent_{layer}"]
    if parent >= 0:
        alpha = compose(alpha, state[f"group_{parent}"])
    return compose(alpha, state[f"flow_{brush}"])


def _changed_pairs(job):
    """Count changes to effective layer and brush values, including setup."""
    fields, frames = job
    state = dict(fields)
    previous = {}
    count = 0
    for batch, _ in frames:
        state.update(batch)
        for layer in range(16):
            opacity = state[f"opacity_{layer}"]
            group = state[f"parent_{layer}"]
            if group >= 0:
                opacity = (2 * opacity * state[f"group_{group}"] + 255) // 510
            for brush in range(8):
                inputs = (opacity, state[f"flow_{brush}"])
                if previous.get((layer, brush)) != inputs:
                    count += 1
                previous[layer, brush] = inputs
    return count


def _direct(job):
    assert type(job) is tuple and len(job) == 2
    initial, frames = job
    state = _fields(initial)
    schema = {f"{name}_{i}" for name, size in (("opacity", 16), ("parent", 16),
                                             ("group", 4), ("flow", 8))
              for i in range(size)}
    assert 1 <= len(state) <= 128 and set(state) == schema
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    k = workload.k()
    assert _integer(k) and 1 <= k <= 256 and k == 8
    total = 0
    answers = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        updates = _fields(changes)
        assert updates.keys() <= state.keys()
        state.update(updates)
        assert type(items) is tuple and max(8, k) <= len(items) <= 2048
        total += len(items)
        scores = []
        for item in items:
            assert _integer(item) and 0 <= item < 2 ** 23
            raw = workload.score(item, state.__getitem__)
            band = workload.post(raw)
            assert _integer(raw) and _integer(band)
            code, last_pixel = divmod(item, 65536)
            layer, brush = divmod(code, 8)
            assert raw == _gain(state, layer, brush) * (last_pixel + 1)
            assert band == -(-raw // (255 * 256))
            scores.append(band)
        winners = sorted(range(len(items)), key=lambda i: (-scores[i], i))[:k]
        answers.append(tuple(winners))
    assert 1024 <= total <= 24000
    return tuple(answers)


def _check(job, known=None):
    before = repr(job).encode("ascii")
    assert len(before) <= 1048576
    expected = _direct(job)
    if known is not None:
        assert expected == known, expected
    result = workload.special(job)
    assert type(result) is tuple and len(result) == len(job[1])
    assert len(repr(result).encode("ascii")) <= 1048576
    for i, reply in enumerate(result):
        assert type(reply) is tuple and len(reply) == len(set(reply)) == workload.k()
        assert all(_integer(pos) and 0 <= pos < len(job[1][i][1]) for pos in reply)
        assert reply == expected[i], (i, reply, expected[i])
    assert repr(job).encode("ascii") == before
    # Reordering simultaneous assignments cannot change the preview.
    initial, frames = job
    reordered = tuple((batch[::-1], items) for batch, items in frames)
    assert workload.special((initial[::-1], reordered)) == expected
    if len(frames) > 16:
        assert workload.special((initial, frames[:16])) == expected[:16]
    return result, expected


def _edges():
    fields = tuple((f"opacity_{j}", 255) for j in range(16))
    fields += tuple((f"parent_{j}", 0 if j == 1 else -1) for j in range(16))
    fields += tuple((f"group_{j}", 128 if j == 0 else 255) for j in range(4))
    fields += tuple((f"flow_{j}", 128 if j == 1 else 255) for j in range(8))

    def item(layer, brush, area):
        return 65536 * (layer * 8 + brush) + area - 1

    # Positions 0 and 1 tie despite different areas. Positions 0 and 6
    # encode identical jobs. A weaker raw area wins the last tied band.
    front = (item(0, 0, 257), item(0, 0, 512), item(0, 0, 769), item(1, 0, 512),
             item(0, 1, 1), item(0, 0, 256), item(0, 0, 257), item(1, 0, 510),
             item(0, 0, 768), item(0, 0, 1))
    items = front + tuple(item(0, 0, n) for n in range(1, 119))
    edits = ((), (("group_0", 0),), (("parent_1", -1),),
             (("opacity_0", 0), ("opacity_1", 0)),
             (("opacity_0", 255), ("opacity_1", 255), ("parent_1", 0), ("group_0", 128)),
             (("flow_0", 0),), (("flow_0", 255),), ())
    base = (2, 8, 0, 1, 3, 6, 4, 5)
    known = (base, (2, 8, 0, 1, 6, 4, 5, 9), (2, 8, 0, 1, 3, 6, 7, 4),
             tuple(range(8)), base, (4, 0, 1, 2, 3, 5, 6, 7), base, base)
    _check((fields, tuple((batch, items) for batch in edits)), known)

    # The parent changes with no immediate opacity change. Subsequent
    # adjustments must follow the new parent, including while hidden.
    moved = ((("group_1", 128),), (("parent_1", 1),), (("group_0", 0),),
             (("group_1", 0),), (("opacity_1", 0),), (("group_1", 255),),
             (("opacity_1", 255),), (("parent_1", 0),))
    _check((fields, tuple((batch, items) for batch in moved)),
           (base, base, base, known[1], known[1], known[1], known[2], known[1]))

    maximum = item(15, 7, 65536)
    large = (maximum,) * 2048
    frames = (((), large), ((("flow_7", 0),), large)) + (((), front[:8]),) * 6
    _check((fields, frames))
    for n in range(257):
        cut = n * 65280
        assert workload.post(cut) == n
        if n < 256:
            assert workload.post(cut + 1) == n + 1
        if n:
            assert workload.post(cut - 1) == n


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch("[A-Za-z0-9 -]{1,60}", label)
    _edges()
    saved = []
    previous = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed) and workload.label() == label
        for name, job in cases.items():
            result, expected = _check(job)
            if name in previous:
                previous_job, previous_result = previous[name]
                assert job[0] != previous_job[0] and job[1] != previous_job[1]
                assert result != previous_result
            previous[name] = job, result
            saved.append((result, expected))
            all_items = tuple(item for _, items in job[1] for item in items)
            pair_count = sum(len({item >> 16 for item in items}) for _, items in job[1])
            print(seed, name, "frames", len(job[1]), "items", len(all_items),
                  "distinct", len(set(all_items)), "layer-brush pairs summed by frame",
                  pair_count, "changed pair inputs", _changed_pairs(job),
                  "repr sizes", len(repr(job)), len(repr(result)))
    assert all(result == expected for result, expected in saved)
    print("ok")


if __name__ == "__main__":
    main()
