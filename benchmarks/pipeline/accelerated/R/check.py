"""Verify the scanner writers against the complete standard-library reply."""
import json
import random
import re

from stream import cases, writer_factory


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def reference(names, values):
    rows = sorted(zip(names, values))
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            + "\n").encode("ascii")


def compare(names, frames, factory):
    expected = [reference(names, frame) for frame in frames]
    snapshot = frames.copy()
    forward, backward = factory(names), factory(names)
    retained = []
    for i, frame in enumerate(frames):
        reply = forward.encode(frame)
        require(type(reply) is bytes and reply == expected[i], ("forward", i))
        retained.append(reply)
        j = len(frames) - i - 1
        other = backward.encode(frames[j])
        require(type(other) is bytes and other == expected[j], ("reverse", j))
    require(retained == expected and snapshot == frames, "ownership")
    return sum(map(len, retained))


def validate(names, frames, factory):
    n, f = len(names), len(frames)
    require(type(names) is tuple and n == len(set(names)) and 4 <= n <= 800, "labels")
    require(all(type(s) is str and len(s) <= 2048 for s in names), "label length")
    require(tuple(sorted(names)) == names and n % 12 == 0, "packing layout")
    require(type(frames) is list and 40 <= f <= 200 and 1000 <= f * n <= 30000, "frames")
    previous = None
    changed = repeats = 0
    rows = n // 12
    for frame in frames:
        require(type(frame) is tuple and len(frame) == n, "full tuple")
        for i in range(0, n, 12):
            row = frame[i:i + 12]
            for j, v in enumerate(row):
                if j in (3, 5, 6, 7):
                    require(v is None or type(v) is str and len(v) <= 2048, "text")
                else:
                    require(type(v) is int and abs(v) <= 10**18, "integer")
                    if j in (0, 1, 2, 9):
                        require(v in (0, 1), "decision")
            accepted, _, held, item, line, missing, _, order, packed, label, count, grams = row
            if order is None:
                require(row == (0, 0, 0, None, 0, None, None, None, 0, 0, 0, 0), "idle")
            else:
                require(line > 0 and 0 <= packed <= count and count > 0 and grams >= 0, "line")
                require(accepted == (packed > 0) and (not accepted or item), "accepted")
                require(label == (packed == count and not held), "label")
                require((missing is None) == (packed == count), "shortage")
            if previous is not None:
                rows += row != previous[i:i + 12]
        if previous is not None:
            changed += sum(x != y for x, y in zip(previous, frame))
            repeats += previous == frame
        previous = frame
    size = compare(names, frames, factory)
    require(size < 4 * 1024**2, "output size")
    print(f"{n} x {f}, {changed}/{n * (f - 1)} scalar changes, {repeats} repeats, "
          f"{rows}/{n // 12 * f} rows including first, {size} bytes")


def edges():
    # Two different Python labels below have the same ASCII JSON spelling.
    names = tuple(sorted(("bay-2", "bay-10", "%(x)s", "%d", "%", "{}", '"\\',
                          "\x00", "\ud800", "\ud83d\ude00", "😀", "z" * 2048)))
    strings = (None, "", "null", "0", "1", "%s%%", "é", "e\u0301", "\udfff",
               "\r\n\t\b\f\x00\x1f\x7f", '"\\', "😀", "\ud83d\ude00", "📦" * 2048)
    numbers = (-(10**18), -1, 0, 1, 9, 10, 999999999999999999, 10**18)
    rows = []
    for bits in range(16):
        flags = [(bits >> j) & 1 for j in range(4)]
        item, missing, note, order = (strings[(bits + j) % len(strings)] for j in range(4))
        line, packed, required, weight = (numbers[(bits + j) % 8] for j in range(4))
        rows.append((flags[0], flags[1], flags[2], item, line, missing, note, order,
                     packed, flags[3], required, weight))
    compare(names, rows + rows[:2], writer_factory)
    compare(names[::-1], [row[::-1] for row in rows], writer_factory)

    # Five bays exercise a final group of one and adjacent changes across the cut.
    names = tuple(f"{bay}/%{key:02d}" for bay in range(5) for key in range(12))
    original = rows[0] * 5
    frames = [original, tuple(list(original))]
    values = list(original)
    for i in (0, 11, 12, 47, 48, 59):
        values[i] = 1 - values[i] if i % 12 == 0 else -values[i]
    frames.append(tuple(values))
    for value in (None, "null", "", "long 📦" * 300, "\ud800", None):
        values[54] = value
        frames.append(tuple(values))
    frames.extend((original, frames[2], original))
    compare(names, frames, writer_factory)


def main():
    before = random.getstate()
    for seed in (1, 2):
        samples = cases(seed)
        require(type(samples) is dict and len(samples) == 2, "case count")
        require(samples == cases(seed), "generation changed")
        for name, sample in samples.items():
            require(re.fullmatch(r"[a-z]+(?:-[a-z]+)*", name), "case name")
            print(seed, name, end="  ")
            validate(*sample)
        require(samples == cases(seed), "input changed")
    edges()
    require(random.getstate() == before, "global random state changed")
    print("All checks passed")


if __name__ == "__main__":
    main()
