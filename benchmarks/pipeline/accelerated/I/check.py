"""Compare complete reports against compact JSON, including sparse reversions."""

import json
from stream import cases


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def reference(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def validate(sample, numeric):
    require(type(sample) is tuple and len(sample) == 3, "sample")
    names, frames, factory = sample
    n = len(names)
    require(type(names) is tuple and 4 <= n <= 800 and len(set(names)) == n, "labels")
    require(all(type(k) is str and len(k) <= 2048 for k in names), "label syntax")
    require(type(frames) is list and 40 <= len(frames) <= 200, "frames")
    require(1000 <= n * len(frames) <= 30000 and callable(factory), "case limits")
    for values in frames:
        require(type(values) is tuple and len(values) == n, "value tuple")
        if numeric:
            require(all(type(v) is int and -960 <= v <= 0 for v in values), "level range")
            require(all(peak >= rms for peak, rms in zip(values[::2], values[1::2])), "crest")
        else:
            require(all(v is None or (type(v) is str and len(v) <= 2048) for v in values),
                    "status type")
    if numeric:
        for before, after in zip(frames, frames[1:]):
            require(all(v >= u - 10 for u, v in zip(before[::2], after[::2])), "peak release")
    else:
        require(sum(row.count(None) for row in frames) == 8 * 16, "telemetry outage")


def compare(names, frames, factory):
    expected = [reference(names, values) for values in frames]
    writer = factory(names)
    results = []
    for frame, exact in zip(frames, expected):
        result = writer.encode(frame)
        require(type(result) is bytes and result == exact, "first pass")
        results.append(result)
    fresh = factory(names)
    for frame, exact in zip(reversed(frames), reversed(expected)):
        reply = fresh.encode(frame)
        require(type(reply) is bytes and reply == exact, "fresh reverse replay")
    require(results == expected, "saved answers")
    return sum(map(len, expected))


def edges(numeric, status):
    names = ("z", "é", "e\u0301", "\\u00e9", "🎧", "\ud83c\udfa7", "\ud800", '"\\\n',
             "%", "%%%s", "%(input)d", "%*.*d", "%b", "", "\x00", "%d%d", "🎤" * 2048)
    numbers = (-10**18, 10**18, -1, 0, 1, -9, 9, -10, 10, -99, 99, -100, 100, 999, 7, 5, 3)
    text = (None, "null", "", "0", "%b", "\r\n", 'quote"', "あ", "low\\high",
            "🎧", "\ud83c\udfa7", "\udfff", "\0", "x" * 2048, "%d", "é", "🎤" * 2048)
    for factory, values in ((numeric, numbers), (status, text)):
        compare(names, [values, values[::-1], tuple(list(values)), values], factory)
        first, second = factory(names), factory(names[::-1])
        for row in (values, values[1:] + values[:1], values):
            require(first.encode(row) == reference(names, row), "first independent writer")
            require(second.encode(row) == reference(names[::-1], row), "second layout")

    # Force updates on both sides of a strip boundary and in a partial final strip.
    for n in (4, 15, 16, 17, 31, 32, 33, 800):
        labels = tuple(f"ch{i:03d}%" for i in reversed(range(n)))
        row = [None] * n
        frames = [tuple(row)]
        for i in (0, n - 1, 15, 16, 31, 32):
            if i < n:
                row[i] = f"signal {i}"
                frames.append(tuple(row))
        alerts = tuple(f"alert {i}" for i in range(n))
        frames.extend((alerts, tuple((" " + s)[1:] for s in alerts), tuple(row), frames[0]))
        compare(labels, frames, status)
        values = tuple(range(n))
        compare(labels, [values, tuple(-i for i in values), values], numeric)


def main():
    print("seed case labels frames changed_slots unchanged_frames output_bytes")
    for seed in (1, 2):
        samples = cases(seed)
        require(type(samples) is dict and set(samples) == {"meter-levels", "input-status"},
                "application names")
        for key, sample in samples.items():
            validate(sample, key == "meter-levels")
            names, frames, factory = sample
            total = compare(names, frames, factory)
            require(total < 4 * 1024**2, "cumulative output")
            changes = [sum(x != y for x, y in zip(a, b)) for a, b in zip(frames, frames[1:])]
            print(seed, key, len(names), len(frames), sum(changes), changes.count(0), total)
        again = cases(seed)
        require(all(samples[k][:2] == again[k][:2] for k in samples), "unchanged replay")
    edges(samples["meter-levels"][2], samples["input-status"][2])


if __name__ == "__main__":
    main()
