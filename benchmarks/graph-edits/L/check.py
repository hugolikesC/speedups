"""Validate the contracts and compare every frame with direct form logic."""

from hashlib import sha256
from json import dumps
import re

from workload import cases


_EXPECTED = {
    1: "dc11af99d98c0a4b26d089855e5a29194265b3a2d92e35c8cda1aba22f156d63",
    2: "2b978f83e7eaeb170c5af62da5f2ad7cc5079d06da9a1756fed5e656c8ed30b2",
}


def _parse(text):
    if re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", text):
        return 60 * int(text[:2]) + int(text[-2:])
    return None


def _day(opened, start, end, left, right):
    if not opened:
        return None, 0
    a, b = _parse(start), _parse(end)
    if a is None or b is None or a >= b:
        return "hours", None
    if left == right == "":
        return None, b - a
    c, d = _parse(left), _parse(right)
    if c is None or d is None or not a < c < d < b:
        return "break", None
    return None, (c - a) + (b - d)


def hours(data):
    days, weeks = [], []
    save = 1
    index = 8
    for required in data[:8]:
        total, valid = 0, True
        for _ in range(7):
            error, work = _day(*data[index:index + 5])
            index += 5
            days.extend((error, work))
            if error:
                valid = False
            else:
                total += work
        if not valid or total < required:
            save = 0
        weeks.extend((total, max(required - total, 0)) if valid else (None, None))
    return tuple(days + weeks + [save])


def _label(profile, row):
    unit, mark, width = profile
    title, normal, offer, badge = row
    title = re.sub(r"\s+", " ", title.strip())
    if not 0 < len(title.encode()) <= width:
        return "title", None
    if normal < 1 or (offer is not None and (offer < 1 or offer >= normal)):
        return "price", None
    whole, fraction = divmod(normal if offer is None else offer, 100)
    line = unit + str(whole) + mark + str(fraction).zfill(2)
    if offer is not None:
        if not badge.strip():
            return "caption", None
        line = re.sub(r"\s+", " ", badge.strip()) + " " + line
    if len(line.encode()) > width:
        return "overflow", None
    return None, (title + "\n" + line).encode()


def labels(data):
    previews, sheets = [], []
    errors = size = 0
    for start in range(3, len(data), 32):
        bad = length = 0
        for index in range(start, start + 32, 4):
            issue, packet = _label(data[:3], data[index:index + 4])
            previews.extend((issue, packet))
            if issue:
                bad += 1
            else:
                length += len(packet)
        sheets.extend((bad, length))
        errors += bad
        size += length
    return tuple(previews + sheets + [errors, size])


def _copy(value):
    """Check the value domain and reconstruct equal callback arguments."""
    if value is None:
        return None
    if type(value) is int:
        assert -(1 << 63) <= value < (1 << 63)
        return int(str(value))
    if type(value) is str:
        assert len(value.encode()) < 4096
        return value.encode().decode()
    assert type(value) is bytes and len(value) < 4096
    return bytes(bytearray(value))


def _shape(case):
    assert type(case) is tuple and len(case) == 4
    initial, nodes, targets, frames = case
    assert type(initial) is type(nodes) is type(targets) is tuple
    assert type(frames) is list and 36 <= len(frames) <= 160 and frames[0] == {}
    m, n = len(initial), len(nodes)
    assert 10 <= m <= 600 and 200 <= n <= 3000 and 1 <= len(targets) <= 160
    assert 20000 <= n * len(frames) <= 120000
    assert all(type(p) is int and 0 <= p < m + n for p in targets)
    live = set(targets)
    for j in reversed(range(n)):
        pair = nodes[j]
        assert type(pair) is tuple and len(pair) == 2
        fn, parents = pair
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < m + j for p in parents)
        if m + j in live:
            live.update(parents)
    assert len(live) == m + n
    for x in initial:
        _copy(x)
    for edit in frames:
        assert type(edit) is dict
        for p, x in edit.items():
            assert type(p) is int and 0 <= p < m
            _copy(x)


def replay(case, oracle):
    _shape(case)
    initial, nodes, targets, frames = case
    inputs = list(initial)
    answers = []
    for edit in frames:
        for index, x in edit.items():
            inputs[index] = x
        values = inputs.copy()
        for fn, parents in nodes:
            result = fn(*(values[p] for p in parents))
            _copy(result)
            again = fn(*(_copy(values[p]) for p in parents))
            assert type(again) is type(result) and again == result
            values.append(result)
        answer = tuple(values[p] for p in targets)
        for actual, expected in zip(answer, oracle(inputs), strict=True):
            assert type(actual) is type(expected) and actual == expected
        answers.append(answer)
    return answers


def _record(trace, name, case, answers):
    """Pin structure, edit order and complete output across interpreters."""
    initial, nodes, targets, frames = case
    graph = [(fn.__qualname__, parents) for fn, parents in nodes]
    edits = [list(edit.items()) for edit in frames]
    record = (name, initial, graph, targets, edits, answers)
    trace.update(dumps(record, ensure_ascii=True, separators=(",", ":"),
                       default=lambda x: {"bytes": x.hex()}).encode("ascii"))


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    oracles = {"service-desk-hours": hours, "shelf-label-preflight": labels}
    for seed in (1, 2):
        trace = sha256()
        streams = cases(seed)
        assert type(streams) is dict and list(streams) == list(oracles)
        for name, case in streams.items():
            answers = replay(case, oracles[name])
            _record(trace, name, case, answers)
            initial, nodes, targets, frames = case
            if name == "service-desk-hours":
                assert all(len(edit) == 1 for edit in frames[1:])
                ready = [0, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 1]
                assert [a[-1] for a in answers] == [1] + ready * 8
            else:
                assert all(len(edit) == len(initial) for edit in frames[5::5])
                issues = {code for a in answers for code in a[:96:2]}
                assert issues == {None, "title", "price", "caption", "overflow"}
                for i in range(0, len(answers), 5):
                    assert answers[i + 2][-2] > 0
                    assert all(answers[i + j][-2] == 0 for j in (1, 3, 4))
            print(seed, name, len(initial), "inputs,", len(nodes), "nodes,",
                  len(targets), "targets,", len(frames), "frames passed")
        assert trace.hexdigest() == _EXPECTED[seed], "graph, edits or answers changed"


if __name__ == "__main__":
    main()
