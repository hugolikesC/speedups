"""Check scalar streams and compare each complete reply with the literal JSON reference."""
import json
import re

from stream import CounterWriter, DashboardWriter, _sample, cases


def _require(ok, message):
    if not ok:
        raise AssertionError(message)


def reference(names, values):
    rows = sorted(zip(names, values))
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            + "\n").encode("ascii")


def _string(value):
    return type(value) is str and len(value) <= 2048


def _scalar(value):
    return (value is None or _string(value) or
            (type(value) is int and -10**18 <= value <= 10**18))


def check_writer(names, frames, writer_factory):
    """Also usable with small schema-specific test streams."""
    original = tuple(frames)
    expected = [reference(names, row) for row in original]
    retained = []
    for run in (1, 2):
        writer = writer_factory(names)
        _require(callable(getattr(writer, "encode", None)), "missing encode method")
        for i, row in enumerate(original):
            reply = writer.encode(row)
            _require(type(reply) is bytes and reply == expected[i],
                     f"incorrect JSON on run {run}, frame {i}")
            retained.append(reply)
        # Labels, rows and their contents are immutable. Check the outer list too.
        _require(len(frames) == len(original) and all(a is b for a, b in zip(frames, original)),
                 "writer changed the frame list")
    _require(retained == expected + expected, "a retained reply changed")
    return expected


def validate(sample):
    _require(type(sample) is tuple and len(sample) == 3, "invalid stream")
    names, frames, factory = sample
    _require(type(names) is tuple and 4 <= len(names) <= 800 and
             all(map(_string, names)) and len(set(names)) == len(names), "invalid labels")
    _require(type(frames) is list and 40 <= len(frames) <= 200, "frame count")
    _require(1000 <= len(names) * len(frames) <= 30_000, "scalar slot count")
    for i, row in enumerate(frames):
        _require(type(row) is tuple and len(row) == len(names) and all(map(_scalar, row)),
                 f"invalid scalar row at frame {i}")
    _require(callable(factory), "missing writer factory")
    replies = check_writer(names, frames, factory)
    _require(sum(map(len, replies)) < 4 * 1024**2, "stream reaches or exceeds 4 MiB")
    return replies


def _telemetry(sample, dashboard):
    names, frames, _ = sample
    _require(len(names) == (108 if dashboard else 216) and len(frames) == 120,
             "unexpected pool size")
    pool = "branch" if dashboard else "edge"
    columns = ("cache_capacity_bytes", "cache_resident_bytes", "errors_per_s", "hits_per_s",
               "latency_p50_us", "latency_p95_us", "latency_p99_us", "requests_per_s",
               "status" if dashboard else "status_code")
    paths = tuple(f"{pool}/{node:02d}/{key}" for node in range(len(names) // 9) for key in columns)
    _require(names == paths == tuple(sorted(names)), "incorrect field layout")
    states = set()
    for t, values in enumerate(frames):
        for i in range(0, len(names), 9):
            row = values[i:i + 9]
            size, used, errors, hits, p50, p95, p99, rate, status = row
            states.add(status)
            node = i // 9
            capacity = (1 + node % 3) * (64 if dashboard else 512) * 1024**2
            _require(size == capacity, "capacity changed")
            if dashboard:
                _require((used is None) == (node in (2, 3) and 28 <= t < 52), "outage window")
                _require((rate == 0) == (node == 6 and 20 <= t < 92), "idle window")
            if dashboard and t:
                # Only the pair due for a new sample may have changed.
                if t % 2 or i // 18 != (t // 2 - 1) % 6:
                    _require(row == frames[t - 1][i:i + 9], "unexpected branch refresh")
            if used is None:
                _require(dashboard and row[1:8] == (None,) * 7 and status == "unknown",
                         "invalid missing report")
                continue
            _require(0 <= used <= size and 0 <= errors <= rate - hits <= rate,
                     "inconsistent cache counters")
            if rate == 0:
                _require(dashboard and status == "idle" and row[4:7] == (None,) * 3,
                         "invalid idle report")
                continue
            _require(0 < p50 <= p95 <= p99, "unordered latencies")
            code = 2 if errors * 100 > rate or p99 > 80000 else int(used * 2 < size)
            expected = ("healthy", "warming", "degraded")[code] if dashboard else code
            _require(status == expected, "incorrect health state")
    expected = {"healthy", "warming", "degraded", "idle", "unknown"} if dashboard else {0, 1, 2}
    _require(states == expected, "incomplete state coverage")


def _adversarial():
    # The final two keys differ as raw strings but have identical JSON escapes.
    labels = ("", "%", "%%", "%(k)d", "%b", "x\n\t", '"', "\\", "\0",
              "é", "e\u0301", "\ud800", "\udfff", "Z", "%d" * 1024, "\u2028",
              "\U0001f680", "\ud83d\ude80")
    n = 10**18
    ints = (-n, n, 0, -1, 1, 42) * 3
    check_writer(labels, [ints, ints[::-1], (0,) * 18, ints], CounterWriter)
    live = (n, n - 1, 0, 4, 9, 9, 9, 5, '"ok"\n%\ud800')
    idle = (n, 0, 0, 0, None, None, None, 0, "idle")
    missing = (n,) + (None,) * 7 + ("?",)
    other = (n, n, 0, 1, 1, 1, 1, 1, "波" * 2048)
    ordered = tuple(sorted(labels))
    for names in (ordered, labels):
        permutation = [ordered.index(k) for k in names]
        rows = [missing + other, idle + other, live + other, live + other,
                live + missing, other + idle, missing + other]
        frames = [tuple(row[j] for j in permutation) for row in rows]
        check_writer(names, frames, DashboardWriter)

    # Fixed histogram limits give a hand-checkable nearest rank at 95 of 100.
    def minimum(limit):
        return 0

    _require(_sample(minimum, 100, 80, 100, True)[4:7] == (80, 45000, 120000),
             "wrong nearest ranks at a bucket boundary")
    _require(_sample(minimum, 100, 80, 1, False)[4:7] == (3000,) * 3,
             "wrong quantiles for one request")


def main():
    _adversarial()
    for seed in (1, 2):
        first, second = cases(seed), cases(seed)
        for batch in (first, second):
            _require(type(batch) is dict and len(batch) == 2 and
                     all(type(k) is str and re.fullmatch(r"[a-z]+(?:-[a-z]+)*", k)
                         for k in batch), "expected two distinct lowercase case names")
        _require(tuple(first) == tuple(second), "case names or order changed")
        for name, sample in first.items():
            other = second[name]
            replies, repeated = validate(sample), validate(other)
            _telemetry(sample, name == "branch-dashboard")
            _require(sample[:2] == other[:2] and replies == repeated,
                     f"{name} failed to reproduce for seed {seed}")
            repeated_frames = sum(x == y for x, y in zip(replies, replies[1:]))
            changes = sum(a != b for x, y in zip(sample[1], sample[1][1:]) for a, b in zip(x, y))
            print(name, "seed", seed, "bytes", sum(map(len, replies)),
                  "unchanged updates", repeated_frames, "changed fields", changes)


if __name__ == "__main__":
    main()
