"""Validate the generated calendar, including exact types and key order."""

import hashlib
import json
from datetime import datetime, timedelta

from records import cases


def _text(value):
    assert type(value) is str and len(value) <= 4096
    value.encode("utf-8", errors="strict")


def _items(record):
    # Include types so a true flag cannot silently become the integer one.
    return [(k, type(v), v) for k, v in record.items()]


def _wire(record):
    assert type(record) is dict and 1 <= len(record) <= 400
    for key, value in record.items():
        _text(key)
        if type(value) is str:
            _text(value)
        elif type(value) is int:
            assert -(2**63) <= value < 2**63
        else:
            assert value is None or type(value) is bool
    data = json.dumps(record, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")
    assert _items(json.loads(data)) == _items(record)
    return data


def _reordered(a, b):
    assert set(_items(a)) == set(_items(b))
    assert tuple(a) != tuple(b) and _wire(a) != _wire(b)


def _calendar(rows):
    hits = []
    for week in range(10):
        block = rows[11 * week:11 * (week + 1)]
        details = [i for i, row in enumerate(block) if next(iter(row)) == "status"]
        assert len(details) == 1 and details[0] > 0
        i = details[0]
        _reordered(block[i - 1], block[i])
        hits.extend(block[:i] + block[i + 1:])
    assert all(next(iter(r)) == "start" for r in hits)
    starts = [r["start"] for r in hits]
    assert starts == sorted(set(starts))
    assert any(s.startswith("2044-02-29") for s in starts)
    assert any(not r["all_day"] and r["start"][:10] != r["end"][:10] for r in hits)
    grouped = sorted(hits, key=lambda r: (r["space"], r["start"]))
    for hit, result in zip(grouped, rows[110:]):
        assert next(iter(result)) == "space"
        _reordered(hit, result)

    schedule = {}
    assert {r["status"] for r in hits} == {"scheduled", "retimed", "cancelled"}
    for r in hits:
        a, b = (datetime.fromisoformat(r[k]) for k in ("start", "end"))
        assert a < b and type(r["all_day"]) is bool
        if r["all_day"]:
            assert len(r["start"]) == len(r["end"]) == 10 and b - a == timedelta(days=1)
        assert ("previous_start" in r) == (r["status"] == "retimed")
        planned = datetime.fromisoformat(r.get("previous_start", r["start"]))
        if r["status"] == "retimed":
            assert a - planned == timedelta(minutes=15)
        schedule.setdefault(r["title"], []).append(planned)
        if r["status"] == "cancelled":
            assert "reason" in r and r.keys().isdisjoint(("capacity", "places_left", "fee_cents"))
        elif r.get("drop_in"):
            assert r["fee_cents"] == 0 and "places_left" not in r
        else:
            left = r["places_left"]
            assert left is None or (type(left) is int and 0 <= left <= r["capacity"])
            assert ("waitlist" in r) == (left == 0)
            assert ("warning" in r) == (left is not None and 1 <= left <= 4)
    assert len(schedule) == 10
    for dates in schedule.values():
        assert len(dates) == 10
        assert all(b - a == timedelta(weeks=1) for a, b in zip(dates, dates[1:]))
    assert any("places_left" not in r for r in hits)
    assert any(r.get("places_left", 1) is None for r in hits)
    assert any(r.get("places_left") == 0 for r in hits)


def _check(seed):
    result = cases(seed)
    assert type(result) is dict and list(result) == ["calendar-search"]
    rows = result["calendar-search"]
    assert type(rows) is list and len(rows) == 210
    assert len({id(r) for r in rows}) == len(rows)
    fields = sum(map(len, rows))
    assert 1500 <= fields <= 40000
    replies = list(map(_wire, rows))
    assert replies == list(map(_wire, cases(seed)["calendar-search"]))
    total = sum(map(len, replies))
    assert total < 4 * 1024**2
    _calendar(rows)
    shapes = len(set(map(frozenset, rows)))
    layouts = len(set(map(tuple, rows)))
    keys = set().union(*rows)
    optional = keys - set.intersection(*(set(r) for r in rows))
    changed = sum(a.keys() != b.keys() for a, b in zip(rows, rows[1:]))
    assert layouts > shapes > 1 and optional and changed
    assert any(not k.isascii() for k in keys)
    assert sum(a == b for a, b in zip(rows, rows[1:])) == 10
    digest = hashlib.sha256()
    for data in replies:
        digest.update(len(data).to_bytes(4, "big"))
        digest.update(data)
    print(f"seed {seed}  {fields} fields, {shapes} key sets, {layouts} orders, {total} bytes")
    print(f"{len(optional)} optional keys, {changed} key set changes")
    print(digest.hexdigest())


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for test_seed in (1, 2):
        _check(test_seed)


if __name__ == "__main__":
    main()
