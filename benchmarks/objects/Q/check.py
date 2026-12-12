"""Validate the two synthetic queue streams without relying on a candidate writer."""

from hashlib import sha256
import json
import random

from records import cases


def compact(row):
    return json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def validate(row, minute):
    assert type(row) is dict and 1 <= len(row) <= 400
    cards = {}
    for key, value in row.items():
        assert type(key) is str and len(key) <= 4096
        if type(value) is str:
            assert len(value) <= 4096
        elif type(value) is int:
            assert -(2**63) <= value < 2**63
        else:
            assert type(value) is bool or value is None
        if "." in key:
            title, field = key.rsplit(".", 1)
            cards.setdefault(title, {})[field] = value

    header = ("minute", "queued", "completed")
    assert tuple(row)[:3] == header and all(type(row[k]) is int for k in header)
    assert row["minute"] == minute and len(cards) == 20
    for count in ("queued", "completed"):
        assert row[count] == sum(card[count] for card in cards.values())

    paused = 0
    for card in cards.values():
        fields = ("queued", "completed", "status", "running", "label")
        depth = card["queued"]
        assert type(depth) is type(card["completed"]) is int
        assert depth >= 0 and card["completed"] >= 0
        if card["running"] is False:
            paused += 1
            assert tuple(card) == fields + ("since",)
            assert 0 <= minute - card["since"] < 12
            assert card["status"] == "paused" and type(card["label"]) is str
        else:
            assert tuple(card) == fields and card["running"] is True
            expected = "idle" if depth == 0 else "ready" if depth < 10 else "busy"
            assert card["status"] == expected
            assert card["label"] == ("High backlog" if depth >= 10 else None)
    assert paused <= 1 and len(row) == 103 + paused


def check(seed):
    result = cases(seed)
    assert type(result) is dict and list(result) == ["queue-dashboard"]
    frames = result["queue-dashboard"]
    assert type(frames) is list and len(frames) == 160
    assert len({id(row) for row in frames}) == len(frames)
    for minute, row in enumerate(frames):
        validate(row, minute)

    fields = sum(map(len, frames))
    output = list(map(compact, frames))
    size = sum(map(len, output))
    assert 1500 <= fields <= 40000 and size < 4 * 1024**2
    replay = cases(seed)["queue-dashboard"]
    assert output == list(map(compact, replay))
    assert all(first is not second for first, second in zip(frames, replay))

    changed = shared = inserts = deletes = schemas = moves = shifted = 0
    for before, after in zip(frames, frames[1:]):
        arrivals = sum(after[k] - before[k] for k in ("queued", "completed"))
        assert 1 <= arrivals <= 6
        common = [k for k in before if k in after]
        edits = sum(
            type(before[k]) is not type(after[k]) or before[k] != after[k]
            for k in common
        )
        assert 2 <= edits <= 10
        changed += edits
        shared += len(common)
        inserts += len(after) - len(common)
        deletes += len(before) - len(common)
        schemas += before.keys() != after.keys()
        moves += common != [k for k in after if k in before]
        previous = {k: i for i, k in enumerate(before)}
        shifted += sum(previous[k] != i for i, k in enumerate(after) if k in previous)
    assert (inserts, deletes, schemas, moves) == (9, 9, 9, 2)
    print(f"seed {seed} | {fields} fields | {size} bytes")
    print(f"{shared} retained keys | {changed} changed values | {shifted} shifted positions")
    digest = sha256(b"".join(output)).hexdigest()
    print(digest)
    return digest


if __name__ == "__main__":
    state = random.getstate()
    first, second = check(1), check(2)
    assert first != second and random.getstate() == state
