"""Full-response differential checks and deployment invariants. No timing."""
import json
import random

from stream import _allocate, cases


def require(ok, what):
    if not ok:
        raise AssertionError(what)


def reference(names, values):
    text = json.dumps(sorted(zip(names, values)), ensure_ascii=True,
                      allow_nan=False, separators=(",", ":"))
    return (text + "\n").encode("ascii")


def scalar(x):
    return (x is None or (type(x) is str and len(x) <= 2048)
            or (type(x) is int and abs(x) <= 10**18))


def verify(sample):
    require(type(sample) is tuple and len(sample) == 3, "sample")
    names, frames, factory = sample
    require(type(names) is tuple and 4 <= len(names) <= 800, "names")
    require(len(set(names)) == len(names) and all(type(x) is str and scalar(x) for x in names),
            "label type or uniqueness")
    require(type(frames) is list and 40 <= len(frames) <= 200, "frames")
    require(1000 <= len(frames) * len(names) <= 30000 and callable(factory), "case size")
    original = frames.copy()
    forward = factory(names)
    reverse = factory(names[::-1])
    held = []
    for i, values in enumerate(frames):
        require(type(values) is tuple and len(values) == len(names) and all(map(scalar, values)),
                "frame values")
        expected = reference(names, values)
        a, b = forward.encode(values), reverse.encode(values[::-1])
        require(type(a) is bytes and type(b) is bytes and a == b == expected, f"frame {i}")
        held.append((a, b, expected))
    require(frames == original, "source changed")
    writer = factory(names)
    for values, (a, b, expected) in zip(reversed(frames), reversed(held)):
        require(a == b == expected == writer.encode(values), "retention or reverse replay")
    size = sum(len(answer) for answer, _, _ in held)
    require(size < 4 * 1024**2, "response volume")
    changes = [sum(x != y for x, y in zip(left, right)) for left, right in zip(frames, frames[1:])]
    return len(names), len(frames), sum(changes), changes.count(0), size


def handover(frames):
    hosts = set(frames[0])
    drained = set()
    require(len(hosts) == 8, "host count")
    for i, row in enumerate(frames):
        phase = i % 16
        require(row.count(None) == int(phase in (2, 3, 12, 13)), "hold schedule")
        missing = hosts.difference(row)
        require(len(missing) == int(6 <= phase <= 10), "drain duration")
        drained.update(missing)
        if i:
            moved = sum(x != y for x, y in zip(row, frames[i - 1]))
            require((moved > 1) == (phase in (6, 11)), "multi-group failover")
    require(drained == hosts, "untested drain")
    for history in zip(*frames):
        regions = {s.split(" · ")[0] for s in history if s is not None}
        require(len(regions) == 1, "assignment crossed a regional boundary")


def replicas(frames):
    require(_allocate(6, (1, 1, 1, 1), 2) == [1, 1, 2, 2], "cyclic ties")
    require(_allocate(6, (0, 1, 3, 0), 2) == [0, 1, 5, 0], "zero headroom")
    for i, row in enumerate(frames):
        require(all(type(v) is int and 0 <= v <= 9 for v in row), "replica range")
        window, phase = divmod(i, 16)
        if 6 <= phase <= 10:
            require(not any(row[window % 4::4]), "assigned to a drained cluster")
        if phase == 6:
            require(sum(v > 0 for v in frames[i - 1][window % 4::4]) > 1, "idle drain")
    for offset in range(0, len(frames[0]), 4):
        totals = [sum(row[offset:offset + 4]) for row in frames]
        require(2 <= min(totals) <= max(totals) <= 9 and max(totals) - min(totals) <= 2,
                "service demand")


def adversarial(factory):
    # These labels have the same escaped width, despite their differing raw lengths.
    equal_width = ("é", "%s%d%s", "\ud800", 'a"bcd', "\n1234", "東")
    names = equal_width + tuple(f"z{i:05d}" for i in range(75))
    require(len({len(json.dumps(k)) for k in names}) == 1, "expected equal escaped widths")
    controls = "".join(chr(i) for i in range(32)) + '\x7f"\\/\u2028'
    odd = ("", "a\n", "😀", "\ud83d\ude00", "\udfff", "e\u0301", "é", "%%", controls,
           "🧱" * 2048)
    samples = (0, 9, 10, 48, 57, 255, 256, -1, 10**18, -10**18, None, "", "null", "0",
               "100% s", controls, "\ud800", "😀", "\ud83d\ude00", "🔧" * 2048)
    for keys in ((), odd, names, names[:1], names[:23], names[:24], names[:25],
                 names[:48], names[:49]):
        writer = factory(keys)
        digits = tuple(i % 10 for i in range(len(keys)))
        first = writer.encode(digits)
        require(first == reference(keys, digits), "initial digits")
        if not keys:
            continue
        for index, x in enumerate(samples):
            pos = index % len(keys)
            current = digits[:pos] + (x,) + digits[pos + 1:]
            require(writer.encode(current) == reference(keys, current), "scalar fallback")
            require(writer.encode(digits) == first, "return to digits")
        # Beyond the token cache's capacity, with edits straddling section boundaries.
        values = [f"distinct {i}" for i in range(len(keys))]
        for pos in (0, 23, 24, 47, 48, 79, 80):
            values[pos % len(keys)] = f"replacement {pos}"
            expected = reference(keys, values)
            require(writer.encode(tuple(values)) == expected, "section update")
            require(writer.encode(tuple(values)) == expected, "equal distinct tuples")
        require(first == reference(keys, digits), "retained output")


def main():
    before = random.getstate()
    checks = {"cluster-handover": handover, "replica-rebalance": replicas}
    print("seed case labels frames changes unchanged bytes")
    for seed in (1, 2):
        streams = cases(seed)
        repeat = cases(seed)
        require(type(streams) is dict and streams.keys() == checks.keys(), "case names")
        for label, check in checks.items():
            sample = streams[label]
            stats = verify(sample)
            require(sample[:2] == repeat[label][:2], "generation differs")
            check(sample[1])
            if seed == 1:
                adversarial(sample[2])
            print(seed, label, *stats)
    require(before == random.getstate(), "global random state changed")


if __name__ == "__main__":
    main()
