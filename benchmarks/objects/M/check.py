"""Validate the scalar contract, replay scoring and check raw field order."""

import json

from records import cases


def _wire(record):
    assert type(record) is dict and 1 <= len(record) <= 400
    for key, value in record.items():
        assert type(key) is str and len(key) <= 4096
        if type(value) is int:
            assert -(2**63) <= value < 2**63
        else:
            assert value is None or (type(value) is str and len(value) <= 4096)
    # Strict UTF-8 encoding rejects surrogate code points.
    return json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def _check(seed):
    streams = cases(seed)
    assert type(streams) is dict and set(streams) == {"rhythm-leaderboard"}
    frames = streams["rhythm-leaderboard"]
    assert type(frames) is list and len(frames) == 192
    replay = cases(seed)["rhythm-leaderboard"]
    assert len(replay) == len(frames)

    seats = [f"p{i:02d}" for i in range(1, 17)]
    last_miss = dict.fromkeys(seats, 0)
    points = {s: [] for s in seats}
    perfects = dict.fromkeys(seats, 0)
    chart = frames[0]["chart"]
    previous = []
    fields = small = size = set_changes = order_changes = 0
    shared = changed = 0
    offsets = set()

    for note, record in enumerate(frames, 1):
        wire = _wire(record)
        assert wire == _wire(replay[note - 1])
        fields += len(record)
        small += sum(type(v) is int and -255 <= v <= 255 for v in record.values())
        size += len(wire)

        # Reconstruct each score from its tap history. A zero offset is a hit.
        combos = {}
        for seat in seats:
            offset = record[seat + ".offset_ms"]
            offsets.add(offset)
            if offset is None:
                last_miss[seat] = note
            else:
                assert type(offset) is int and -64 <= offset <= 64
                perfects[seat] += int(-20 <= offset <= 20)
            run = combos[seat] = note - last_miss[seat]
            award = 0 if not run else 100 - abs(offset) + min(run, 80) // 4
            points[seat].append(award)

        scores = {s: sum(points[s]) for s in seats}
        order = sorted(seats, key=lambda s: (-scores[s], -combos[s], s))
        expected = [("chart", chart), ("note", note), ("notes_left", 192 - note),
                    ("leader", order[0])]
        for rank, seat in enumerate(order, 1):
            key = seat + "."
            expected.append((key + "rank", rank))
            if previous and previous[rank - 1] != seat:
                expected.append((key + "move", previous.index(seat) + 1 - rank))
            expected.extend((
                (key + "score", scores[seat]),
                (key + "gap", max(scores.values()) - scores[seat]),
                (key + "points", points[seat][-1]),
                (key + "combo", combos[seat]),
                (key + "perfects", perfects[seat]),
                (key + "offset_ms", record[key + "offset_ms"]),
            ))
            if combos[seat] in range(16, 193, 16):
                expected.append((key + "flash", f"{combos[seat]}× combo"))

        assert list(record.items()) == expected, (seed, note)
        assert json.loads(wire, object_pairs_hook=list) == expected
        if previous:
            prior = frames[note - 2]
            set_changes += prior.keys() != record.keys()
            order_changes += previous != order
            common = record.keys() & prior.keys()
            shared += len(common)
            changed += sum(record[key] != prior[key] for key in common)
        previous = order

    assert 1500 <= fields <= 40000 and size < 4 * 1024 * 1024
    assert set_changes and order_changes and small > fields // 2
    assert None in offsets and 0 in offsets and changed > shared // 2
    print(f"seed {seed}  {fields} fields  {small} small integers  {size} bytes"
          f"  keys {set_changes}  order {order_changes}  changed {changed}/{shared}")


if __name__ == "__main__":
    _check(1)
    _check(2)
