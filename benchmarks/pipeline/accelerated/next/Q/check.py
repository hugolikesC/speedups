"""Check complete JSON replies from the generated streams and small test sequences."""
import json
import re
from datetime import datetime, time, timedelta

from stream import DigitWriter, FaceWriter, cases


def _require(condition, message):
    if not condition:
        raise AssertionError(message)


def reference(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def _text(x):
    return type(x) is str and len(x) <= 2048


def _scalar(x):
    return x is None or _text(x) or (type(x) is int and -10**18 <= x <= 10**18)


def check_frames(names, frames, writer_factory):
    """Check the scalar contract and two independent replays, even for tiny fixtures."""
    _require(type(names) is tuple and all(map(_text, names)), "invalid label tuple")
    _require(len(set(names)) == len(names), "duplicate unescaped label")
    _require(callable(writer_factory), "expected a writer factory")
    snapshot = tuple(frames)
    expected = []
    for i, values in enumerate(snapshot):
        _require(type(values) is tuple and len(values) == len(names)
                 and all(map(_scalar, values)), f"invalid values at frame {i}")
        expected.append(reference(names, values))

    held = []
    for attempt in (1, 2):
        writer = writer_factory(names)
        _require(callable(getattr(writer, "encode", None)), "missing encode method")
        replies = []
        for i, values in enumerate(snapshot):
            data = writer.encode(values)
            _require(type(data) is bytes and data == expected[i],
                     f"incorrect reply on pass {attempt}, frame {i}")
            replies.append(data)
        held.append(replies)
        # Rows, labels and scalars are immutable. Also detect replacement of a row.
        _require(len(frames) == len(snapshot) and all(a is b for a, b in zip(frames, snapshot)),
                 "input frames changed during encoding")
    _require(all(replies == expected for replies in held), "retained bytes changed")
    return expected


def validate(sample):
    _require(type(sample) is tuple and len(sample) == 3, "expected a stream triple")
    names, frames, factory = sample
    _require(type(names) is tuple and 4 <= len(names) <= 800, "invalid label count")
    _require(type(frames) is list and 40 <= len(frames) <= 200, "invalid frame count")
    _require(1000 <= len(names) * len(frames) <= 30_000, "invalid scalar count")
    replies = check_frames(names, frames, factory)
    _require(sum(map(len, replies)) < 4 * 1024**2, "output must be under 4 MiB")
    return replies


def _offset(label):
    match = re.fullmatch(r"UTC([+-])([0-9]{2})([0-5][0-9])", label)
    _require(match is not None, "invalid clock label")
    sign, hours, minutes = match.groups()
    delta = timedelta(hours=int(hours), minutes=int(minutes))
    return -delta if sign == "-" else delta


def _clocks(key, names, frames):
    # Use an arbitrary Sunday on a synthetic calendar to check the week boundary.
    sunday = datetime.fromisocalendar(2000, 1, 7)
    if key == "world-clocks":
        _require((len(names), len(frames)) == (40, 150), "wrong wall dimensions")
        offsets = list(map(_offset, names))
        face = time.fromisoformat(frames[0][names.index("UTC+0000")])
        start = datetime.combine(sunday, face)
        step = timedelta(seconds=1)
    else:
        _require((len(names), len(frames)) == (120, 160), "wrong widget dimensions")
        labels = [name[:-2] for name in names[::5]]
        _require(names == tuple(f"{tag}/{d}" for tag in labels for d in range(5)),
                 "incorrect widget positions")
        offsets = list(map(_offset, labels))
        i = names.index("UTC+0000/0")
        day, h10, h1, m10, m1 = frames[0][i:i + 5]
        _require(day == 7, "expected Sunday")
        start = sunday.replace(hour=10 * h10 + h1, minute=10 * m10 + m1)
        step = timedelta(seconds=15)
    _require(len(set(offsets)) == len(offsets), "duplicate offset")
    _require(names == tuple(sorted(names)), "generated layout is unsorted")
    required = {timedelta(minutes=m) for m in (-720, -210, 0, 345, 765, 840)}
    _require(required.issubset(offsets), "missing boundary or fractional offset")
    _require((start + step * (len(frames) - 1)).isoweekday() == 1, "no Monday rollover")
    for tick, row in enumerate(frames):
        local = [start + step * tick + delta for delta in offsets]
        if key == "world-clocks":
            expected = tuple(t.time().isoformat(timespec="seconds") for t in local)
        else:
            digits = "".join(f"{t.isoweekday()}{t.hour:02d}{t.minute:02d}" for t in local)
            expected = tuple(map(int, digits))
        _require(row == expected, f"{key} incorrect display at tick {tick}")
    repeats = sum(a == b for a, b in zip(frames, frames[1:]))
    _require(repeats == (0 if key == "world-clocks" else 120), "wrong update cadence")


def _adversarial():
    # Independent clocks may jump, repeat, or disagree on the current second.
    first = ("23:59:59", "00:00:00", "17:50:02", "01:02:03")
    second = ("00:00:00", "02:22:55", "17:50:02", "23:59:57")
    for labels in (
        ("clock-02", "e%08d!!!", "\ud800yz", "éxy"),
        ("clock-02-face-01", "%s" * 8, "\U0001f680zone", "\ud83d\ude80zone"),
        ("stop", "head", "time", "mark"),
        ("%(k)d", "\0\n\t", '"\\', "%s" * 1024),
    ):
        check_frames(labels, [first, first[::-1], second, second, first], FaceWriter)
        frames = [tuple((d + shift) % 10 for d in range(4)) for shift in range(10)]
        check_frames(labels, frames + [tuple(list(frames[-1])), frames[0]], DigitWriter)


def _run(seed):
    batch = cases(seed)
    _require(type(batch) is dict and set(batch) == {"world-clocks", "weekday-digits"},
             "expected two clock streams")
    wall = set(batch["world-clocks"][0])
    _require({n[:-2] for n in batch["weekday-digits"][0]} <= wall, "unknown widget offset")
    _require({f"UTC{h:+03d}00" for h in range(-12, 15)} <= wall, "missing hourly offset")
    _require(all(timedelta(hours=-12) <= _offset(n) <= timedelta(hours=14) for n in wall),
             "offset outside simulated range")
    results = []
    for key, sample in batch.items():
        _require(_text(key) and re.fullmatch(r"[a-z]+(?:-[a-z]+)*", key), "invalid case name")
        replies = validate(sample)
        names, frames, _ = sample
        _clocks(key, names, frames)
        results.append((key, names, tuple(frames), replies))
    return results


def main():
    _adversarial()
    for seed in (1, 2):
        first = _run(seed)
        _require(first == _run(seed), f"generation or output changed for seed {seed}")
        for key, names, frames, replies in first:
            changes = sum(a != b for x, y in zip(frames, frames[1:]) for a, b in zip(x, y))
            print(key, "seed", seed, "labels", len(names), "frames", len(frames),
                  "bytes", sum(map(len, replies)), "changed fields", changes)


if __name__ == "__main__":
    main()
