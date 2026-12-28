"""Run the packing queue against an independent calculation and a full sort."""

import re

import workload


def integer(value):
    return type(value) is int and abs(value) < 2**63


def fields(pairs):
    assert type(pairs) is tuple
    result = {}
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", name)
        assert name not in result and integer(value)
        if name.startswith("grade_"):
            assert value in (0, 1, 2)
        elif name.startswith("accept_"):
            assert value in (0, 1)
        else:
            assert 0 <= value <= (10000 if name.endswith("_bp") else 100000)
        result[name] = value
    return result


def independent(item, state):
    """Select the rate sheet and round the fee by quotient and remainder."""
    form = item // 8
    grade = state[f"grade_{item}"]
    if grade == 0:
        return -1, "hold"
    if grade == 2:
        tag, fee, pack = "second", "market_bp", "wrap"
    elif state[f"accept_{form}"]:
        tag, fee, pack = "gallery", "gallery_bp", "box"
    else:
        tag, fee, pack = "studio", "studio_bp", "wrap"
    price = state[f"{tag}_{form}"]
    commission, remainder = divmod(price * state[fee], 10000)
    if remainder >= 5000:
        commission += 1
    return max(0, price - commission - state[f"{pack}_{form}"]), tag


def check(payload, name=None):
    assert type(payload) is tuple and len(payload) == 2
    original = repr(payload).encode("ascii")
    assert len(original) <= 2**20
    initial, frames = payload
    state = fields(initial)
    schema = {f"grade_{i}" for i in range(64)}
    for rate in ("accept", "studio", "gallery", "second", "wrap", "box"):
        schema.update(f"{rate}_{i}" for i in range(8))
    schema.update(("studio_bp", "market_bp", "gallery_bp"))
    assert state.keys() == schema and len(state) == 115
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    k = workload.k()
    assert integer(k) and k == 8
    expected = []
    visits = {"hold": 0, "second": 0, "gallery": 0, "studio": 0}
    positions = writes = price_cells = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        replacements = fields(changes)
        assert replacements.keys() <= state.keys()
        state.update(replacements)
        assert type(items) is tuple and k <= len(items) <= 2048
        positions += len(items)
        writes += len(changes)
        # Derive the number of cells in the specialist's update plan.
        if not expected or any(field.endswith("_bp") for field in replacements):
            price_cells += 16
        else:
            price_cells += 2 * len({field[-1] for field in replacements
                                    if not field.startswith("grade_")})
        bands = []
        for lot in items:
            assert integer(lot) and 0 <= lot < 64
            value = workload.score(lot, state.__getitem__)
            want, route = independent(lot, state)
            visits[route] += 1
            assert integer(value) and value == want
            band = workload.post(value)
            assert integer(band) and band == (0 if want < 0 else 1 + min(want, 7500) // 500)
            bands.append(band)
        order = sorted(range(len(items)), key=lambda pos: (-bands[pos], pos))
        expected.append(tuple(order[:k]))
    assert 1024 <= positions <= 24000

    actual = workload.special(payload)
    assert repr(payload).encode("ascii") == original
    assert type(actual) is tuple and len(actual) == len(frames)
    assert len(repr(actual).encode("ascii")) <= 2**20
    for reply, truth in zip(actual, expected):
        assert type(reply) is tuple and all(integer(i) for i in reply)
        assert reply == truth, (reply, truth)
    if name:
        assert 3000 <= positions <= 8000 and all(visits.values())
        print(name, "frames", len(frames), "pieces", positions, "writes", writes,
              "price cells", price_cells, visits)
    return actual


def hand_example():
    # Three occurrences of lot 0 compete with two each of 1, 2 and 8.
    # The remaining positions start on hold.
    initial = {f"grade_{i}": 0 for i in range(64)}
    initial.update(grade_1=2, grade_8=1, gallery_bp=4000, studio_bp=0, market_bp=0)
    for form in range(8):
        for tag, value in (("studio", 1300), ("second", 900), ("gallery", 2500),
                           ("accept", 0), ("wrap", 100), ("box", 100)):
            initial[f"{tag}_{form}"] = value
    items = (0, 1, 2, 8, 0, 2, 4, 8, 1, 0) + (63,) * 118
    edits = (
        (("studio_0", 1700), ("grade_0", 1)),
        (("gallery_0", 2000),),  # Dormant until the next frame.
        (("accept_0", 1),),
        (("grade_2", 1), ("studio_0", 3100)),
        (("grade_0", 2), ("accept_0", 0)),
        (("studio_bp", 5000),),
        (("grade_2", 0), ("grade_8", 0), ("grade_0", 0), ("grade_1", 0)),
        (("grade_63", 2),),
    )
    payload = tuple(initial.items()), tuple((edit, items) for edit in edits)
    assert check(payload) == (
        (0, 4, 9, 3, 7, 1, 8, 2),
        (0, 4, 9, 3, 7, 1, 8, 2),
        (0, 3, 4, 7, 9, 1, 8, 2),
        (0, 2, 3, 4, 5, 7, 9, 1),
        (2, 5, 3, 7, 0, 1, 4, 8),
        (2, 5, 0, 1, 3, 4, 7, 8),
        (0, 1, 2, 3, 4, 5, 6, 7),
        (10, 11, 12, 13, 14, 15, 16, 17),
    )
    return initial


def boundaries():
    state = hand_example()
    seen = []

    def read(field):
        seen.append(field)
        return state[field]

    for grade, accept, path in (
        (0, 0, ["grade_0"]),
        (1, 0, ["grade_0", "accept_0", "studio_0", "studio_bp", "wrap_0"]),
        (1, 1, ["grade_0", "accept_0", "gallery_0", "gallery_bp", "box_0"]),
        (2, 1, ["grade_0", "second_0", "market_bp", "wrap_0"]),
    ):
        state.update(grade_0=grade, accept_0=accept)
        seen.clear()
        assert workload.score(0, read) == independent(0, state)[0]
        assert seen == path
    state["accept_0"] = 0
    state.update(grade_0=1, studio_0=1001, studio_bp=5000, wrap_0=1)
    assert workload.score(0, state.__getitem__) == 499  # Half a cent rounds up.
    assert [workload.post(v) for v in (-1, 0, 499, 500, 7499, 7500, 100000)] == [
        0, 1, 1, 2, 15, 16, 16]
    frames = []
    for turn, size in enumerate((8, 2048, 11, 190, 64, 128, 200, 320)):
        changes = [(f"grade_{i}", (i + turn) % 3) for i in range(64)]
        changes.extend((f"accept_{j}", (turn + j) % 2) for j in range(8))
        changes.extend((("market_bp", 10000), ("gallery_1", 100000), ("box_2", 100000)))
        items = tuple((37 * i + 7 * turn) % 64 for i in range(size))
        frames.append((tuple(reversed(changes)) if turn != 3 else (), items))
    check((tuple(reversed(tuple(state.items()))), tuple(frames)))


def main():
    title = workload.label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", title)
    boundaries()
    first = workload.cases(1)
    second = workload.cases(2)
    for seed, jobs in ((1, first), (2, second)):
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        for kind, payload in jobs.items():
            assert first[kind] != second[kind]
            result = check(payload, f"{seed} {kind}")
            initial, frames = payload
            reordered = initial[::-1], tuple((edit[::-1], items) for edit, items in frames)
            assert workload.special(reordered) == result
    assert title == workload.label()
    print("All full rankings, schema checks and fixed examples passed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
