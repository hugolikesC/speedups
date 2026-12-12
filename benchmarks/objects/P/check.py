"""Check the stream contract and reconstruct every build from its archive."""
import json
import random
import re
from itertools import groupby, product

if __package__:
    from .records import cases
else:
    from records import cases


def _typed(record):
    # Ordinary dict equality ignores order and equates True with 1.
    return [(k, type(v), v) for k, v in record.items()]


def _wire(record):
    assert type(record) is dict and 1 <= len(record) <= 400
    for key, value in record.items():
        assert type(key) is str and len(key) <= 4096
        assert value is None or type(value) in (bool, int, str)
        if type(value) is int:
            assert -(2**63) <= value < 2**63
        elif type(value) is str:
            assert len(value) <= 4096
    raw = json.dumps(record, ensure_ascii=False, allow_nan=False,
                     separators=(",", ":")).encode("utf-8")
    assert _typed(json.loads(raw)) == _typed(record)
    return raw


def _schedule(number, archive, start, artifacts):
    paths = [k.removeprefix("result/") for k in archive if k.startswith("result/")]
    formats = ["html", "text", "xml", "rst"]
    formats.pop((number - 1) % len(formats))
    sources = [p.split("/", 1)[1] for p in paths[:6]]
    assert len(sources) == 6
    assert [tuple(p.split("/", 1)) for p in paths] == list(product(formats, sources))
    assert all(s in "".join(sources) for s in ('"', "é", "e\u0301", "語", "🌐"))

    # Recover all assignments in manifest order using absolute lane availability.
    available = {1: start, 2: start, 3: start}
    events, skipped, fields = [], [], {}
    for path in paths:
        result = archive["result/" + path]
        part = fields[path] = {"result/" + path: result}
        if result is None:
            skipped.append(path)
            part["detail/" + path] = "Skipped pending fixture review"
            continue
        assert type(result) is bool
        ms = part["ms/" + path] = archive["ms/" + path]
        assert type(ms) is int and 20 <= ms <= 260
        lane = min(available, key=lambda i: (available[i], i))
        available[lane] += ms
        events.append((available[lane], lane, path))
        if not result:
            text = part["detail/" + path] = archive["detail/" + path]
            delta = part["line_delta/" + path] = archive["line_delta/" + path]
            assert type(delta) is int and 1 <= abs(delta) <= 9
            match = re.fullmatch(
                r'Expected "(\d+) lines"\n\tobserved "(\d+) lines"\n\tsee artifacts\\(.+\.patch)',
                text,
            )
            assert match and int(match[2]) - int(match[1]) == delta
            assert match[3] not in artifacts
            artifacts.add(match[3])
    assert len(skipped) == int(number % 2 == 0)
    events.sort()  # Finish time, then worker number for simultaneous completions.
    return paths, skipped, events, fields


def _build(number, rows, artifacts):
    archive, start = rows[-1], rows[2]["elapsed_ms"]
    paths, skipped, events, fields = _schedule(number, archive, start, artifacts)
    assert len(rows) == len(events) + 4
    compile_at = rows[1]["elapsed_ms"]
    assert 40 <= compile_at <= 300 and 500 <= start - compile_at <= 2400
    assert 10 <= archive["elapsed_ms"] - events[-1][0] <= 75

    for pos, row in enumerate(rows):
        active, closed = {}, []
        done = pos == len(rows) - 1
        if pos < 2:
            step, clock = ("queue", 0) if pos == 0 else ("compile", compile_at)
        elif done:
            step, clock, closed = "archive", archive["elapsed_ms"], paths
        else:
            n = pos - 2
            step, clock = "test", events[n - 1][0] if n else start
            closed = skipped + [p for _, _, p in events[:n]]
            for _, lane, path in events[n:]:
                active.setdefault(lane, path)
            if n:
                last = closed[-1]
                prefix = "Passed " if archive["result/" + last] else "Mismatch in "
                assert row["message"] == prefix + last
        failed = sum(archive["result/" + p] is False for p in closed)
        passed = sum(archive["result/" + p] is True for p in closed)
        assert type(row["message"]) is str and row["message"]
        assert type(clock) is int
        expected = dict(build=number, step=step, elapsed_ms=clock, planned=18,
                        running=len(active), passed=passed, failed=failed,
                        skipped=len(closed) - passed - failed, done=done,
                        ok=(not failed) if done else None, message=row["message"])
        for lane in sorted(active):
            expected["result/" + active[lane]] = None
            expected["worker/" + active[lane]] = lane
        for path in closed:
            expected.update(fields[path])
        assert _typed(row) == _typed(expected), (number, pos)
    assert archive["failed"] in ((1, 2, 3) if number in (2, 3, 5) else (0,))


def _stream(seed):
    data = cases(seed)
    assert type(data) is dict and list(data) == ["suite-progress"]
    assert type(next(iter(data))) is str
    rows = data["suite-progress"]
    assert type(rows) is list and 60 <= len(rows) <= 250
    wire = [_wire(r) for r in rows]
    total = sum(map(len, rows))
    size = sum(map(len, wire))
    assert 1500 <= total <= 40000 and size < 4 * 1024**2
    replay = cases(seed)["suite-progress"]
    assert wire == [_wire(r) for r in replay]
    assert len({id(r) for r in rows + replay}) == 2 * len(rows)
    blocks = [(i, list(g)) for i, g in groupby(rows, lambda r: r["build"])]
    assert len(blocks) == 6
    artifacts = set()
    for index, (number, block) in enumerate(blocks, 1):
        assert type(number) is int and number == index
        _build(number, block, artifacts)
    pairs = list(zip(rows, rows[1:]))
    changed = sum(a.keys() != b.keys() for a, b in pairs)
    reordered = sum(a.keys() == b.keys() and list(a) != list(b) for a, b in pairs)
    assert changed and reordered
    print(f"seed {seed} | {len(rows)} frames | {total} fields | {size} bytes | "
          f"{changed} key set changes | {reordered} same-set reorders")
    return wire


def check():
    if not __debug__:
        raise RuntimeError("Run the checks without -O")
    state = random.getstate()
    assert _stream(1) != _stream(2)
    assert random.getstate() == state


if __name__ == "__main__":
    check()
