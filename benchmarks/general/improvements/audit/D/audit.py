"""Check spliced window reports and a conditional fixed-suffix reduction."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _jobs(queue):
    if queue and len(queue[0]) == 5:
        return tuple((((a, b, patch),), lo, hi) for a, b, patch, lo, hi in queue)
    return queue


def _read(tag, selected):
    if tag == "flow":
        balance = high = 0
        for change in selected:
            balance += change
            if balance > high:
                high = balance
        return balance, high
    if tag == "lines":
        breaks = width = longest = 0
        first = None
        for octet in selected:
            if octet == 10:
                if first is None:
                    first = width
                breaks += 1
                width = 0
            else:
                width += 1
                if width > longest:
                    longest = width
        return breaks, width if first is None else first, width, longest
    if tag == "rejects":
        return sum(octet != 0 for octet in selected)
    if tag == "peak":
        best = 0
        for sample in selected:
            if sample > best:
                best = sample
            if -sample > best:
                best = -sample
        return best
    raise ValueError(tag)


def _reference(payload):
    """Forward immutable replay, independent of any sharing policy."""
    tag, data, jobs = payload
    out = []
    for changes, lo, hi in _jobs(jobs):
        for a, b, patch in changes:
            assert type(patch) is type(data) and 0 <= a <= b <= len(data)
            data = data[:a] + patch + data[b:]
        assert 0 <= lo <= hi <= len(data)
        out.append(_read(tag, data[lo:hi]))
    return tuple(out)


def _crop(payload):
    """Remove a never-read prefix when every retained change preserves length.

    Return None if the proof fails. The original payload is always usable.
    """
    tag, data, queue = payload
    jobs = _jobs(queue)
    size = len(data)
    depth = 0
    for changes, lo, hi in jobs:
        for a, b, patch in changes:
            size += len(patch) - (b - a)
        if hi > lo:
            depth = max(depth, size - lo)
    if depth > len(data):
        return None
    base = len(data) - depth
    translated = []
    for changes, lo, hi in jobs:
        local = []
        for a, b, patch in changes:
            delta = len(patch) - (b - a)
            if b <= base:
                # Even an insertion exactly at base precedes the old suffix.
                base += delta
            elif a >= base and not delta:
                local.append((a - base, b - base, patch))
            else:
                return None
        start, stop = (lo - base, hi - base) if lo < hi else (0, 0)
        translated.append((tuple(local), start, stop))
    return tag, data[len(data) - depth:], tuple(translated)


def _exact(name, got, want):
    if type(got) is not type(want):
        raise AssertionError((name, "type", type(got), type(want)))
    if type(want) is tuple:
        if len(got) != len(want):
            raise AssertionError((name, "length", len(got), len(want)))
        for i, (x, y) in enumerate(zip(got, want)):
            _exact((name, i), x, y)
    elif got != want:
        raise AssertionError((name, "value", got, want))


def _check(payload, trial, target, name, retained, record=False):
    tag, data, queue = payload
    expected = _reference(payload)
    results = (trial.direct(payload), target.improved(payload))
    for method, result in zip(("direct", "improved"), results):
        _exact((name, method), result, expected)
    # Exercise the sweep independently even on queues below its dispatch gate.
    scan, join, fold, _ = target._operations(tag)
    forced = target._sweep(data, _jobs(queue), scan, join, fold)
    _exact((name, "sweep"), forced, expected)
    crop = _crop(payload)
    if crop is not None:
        _exact((name, "projection"), _reference(crop), expected)
        _exact((name, "cropped call"), target.improved(crop), expected)
    if record:
        retained.append((name, expected, results, forced))
    return crop is not None


def _windows(n):
    for lo in range(n + 1):
        for hi in range(lo, n + 1):
            yield lo, hi


def _round_trips(tag):
    # All old cuts, new windows and inverse edits on a two-item source.
    if tag in ("flow", "peak"):
        big = 1 << 173
        data = (-big, big + 5)
        patches = ((), (-4,), (big + 6, -big), (9, -17, 2))
    else:
        data = b"\n\x00"
        patches = (b"", b"\xff", b"\n\n", b"\x00\n\xfe")
    for a, b in _windows(len(data)):
        for patch in patches:
            size = len(data) + len(patch) - (b - a)
            for lo, hi in _windows(len(data)):
                for left, right in _windows(size):
                    # Reverse the splice in the new coordinate system.
                    queue = (((), lo, hi),
                             (((a, b, patch),), left, right),
                             (((a, a + len(patch), data[a:b]),), lo, hi))
                    yield tag, data, queue


def _boundaries(tag):
    if tag in ("flow", "peak"):
        z = 1 << 220
        source = (z, -z, -4, 6, 8, -2, 5, 1)
    else:
        source = b"\n\x00\xffA\n\nB\n"
    empty = source[:0]
    yield tag, empty, ()
    yield tag, empty, (((), 0, 0),)
    yield tag, source, (((), 1, 8), ((), 2, 2), ((), 0, 7))
    # Empty and full reads, insertions on edges and a wholesale reset.
    yield tag, source, (
        (8, 8, source[:3], 5, 11),
        (0, 1, empty, 0, 10),
        (0, 10, empty, 0, 0),
        (0, 0, source, 0, 8),
        (1, 7, source, 1, 9),
        (10, 10, empty, 10, 10),
    )
    # New boundaries fall inside patches, some of which vanish before a read.
    yield tag, source, (
        ((), 2, 6),
        (((2, 4, source), (4, 9, source[1:4]), (0, 0, source[:2])), 3, 10),
        (((5, 5, source), (5, 13, empty), (1, 8, empty)), 0, 6),
        (((0, 6, source), (1, 7, source[3:5])), 1, 4),
        ((), 0, 4),
    )
    # A real dispatch to the sweep on overlapping wide windows of each type.
    data = source * 2048
    n = len(data)
    yield tag, data, (
        ((), 0, n),
        (((1, 4, source), (n, n + 4, empty)), 3, n + 1),
        (((4, 5, source[2:4]),), 0, n + 2),
        ((), 2, n),
    )


def _revised_log(size, reports):
    # An optional early calibration item alternates in and out. Independently
    # correct the middle of the last five entries. All net changes differ.
    data = (0,) * (size - 5) + (4, -8, 0, 6, -3)
    jobs = []
    for step in range(reports):
        if step % 2:
            early = (1, 2, ())
            length = size
        else:
            early = (1, 1, (7,))
            length = size + 1
        value = (-1 if step % 2 else 1) * (step + 1)
        pos = length - 3
        jobs.append(((early, (pos, pos + 1, (value,))), length - 5, length))
    return "flow", data, tuple(jobs)


def _sweep_work(target, payload):
    tag, data, jobs = payload
    scan, join, fold, _ = target._operations(tag)
    calls = volume = joins = 0

    def observe_scan(source, lo, hi):
        nonlocal calls, volume
        calls += 1
        volume += hi - lo
        return scan(source, lo, hi)

    def observe_join(left, right):
        nonlocal joins
        joins += 1
        return join(left, right)

    def observe_fold(values):
        nonlocal joins
        joins += max(0, len(values) - 1)
        return fold(values)

    answer = target._sweep(data, jobs, observe_scan, observe_join, observe_fold)
    return answer, (calls, volume, joins)


def _cliff(trial, target, retained):
    reports = 48
    work = 3 * reports
    allowance = target._operations("flow")[3]
    budget = work * (allowance + work // 16)
    assert 5 * (reports - 1) < budget
    copies_at_gate = 4 * budget
    previous = None
    for n in (copies_at_gate - 1, copies_at_gate):
        case = _revised_log(n, reports)
        assert _check(case, trial, target, ("calibration", n), retained, True)
        copies = target._copy_volume(case[1], case[2])
        assert copies == n
        answer, counts = _sweep_work(target, case)
        _exact(("calibration", n, "scan counts"), answer, retained[-1][1])
        assert counts == (reports + 2, reports + 4, 2 * reports)
        assert len(set(answer)) == reports
        crop = _crop(case)
        assert len(crop[1]) == 5 and all(len(c) == 1 for c, _, _ in crop[2])
        if previous is not None:
            _exact("extend unread prefix", answer, previous)
        previous = answer
        print("calibration length", n, "dispatch inferred from copy budget",
              "plain" if copies < copies_at_gate else "sweep")
        print("  plain copy units", copies, "suffix positions changing offsets",
              reports * (n - 1), "selected items", 5 * reports)
        print("  forced sweep calls, items, equivalent joins", counts,
              "projected source length", len(crop[1]))


def main():
    if len(argv) != 3:
        raise SystemExit("expected trial.py and improved.py")
    trial = _load("trial", argv[1])
    target = _load("improvement", argv[2])
    retained = []
    for tag in ("flow", "peak", "lines", "rejects"):
        total = projected = 0
        for payload in _round_trips(tag):
            total += 1
            projected += _check(payload, trial, target, (tag, "inverse", total),
                                retained, total % 151 == 0)
        print(tag, total, "round trips,", projected, "accepted projections")
        for i, payload in enumerate(_boundaries(tag), 1):
            _check(payload, trial, target, (tag, "boundary", i), retained, True)
        print(tag, i, "boundary and wide-window jobs")
    _cliff(trial, target, retained)
    for name, expected, outputs, forced in retained:
        for result in (*outputs, forced):
            _exact((name, "retained"), result, expected)
    print("ok", len(retained), "sets of saved answers rechecked")


if __name__ == "__main__":
    main()
