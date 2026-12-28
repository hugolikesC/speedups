"""Verify both streams and compare layout with an independent line partition."""

import re

import workload


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def integer(value):
    return type(value) is int and abs(value) < 2**63


def bounded(obj):
    text = repr(obj)
    require(text.isascii() and len(text) <= 2**20, "ASCII representation bound")
    return text


def independent(item):
    # Decode by division, then minimize line count over all legal breakpoints.
    shape, room = divmod(item, 512)
    shape, photo = divmod(shape, 512)
    shape, extra = divmod(shape, 32)
    require(item >= 0 and room <= 504 and 1 <= photo <= 378, "page geometry")
    words = []
    while shape:
        shape, word = divmod(shape, 16)
        words.append(word)
    require(1 <= len(words) <= 10 and min(words) >= 1, "caption advances")
    best = [0]
    for end in range(1, len(words) + 1):
        used = -1
        lines = end
        for start in range(end - 1, -1, -1):
            used += 1 + words[start]
            if used > 16 + extra:
                break
            lines = min(lines, best[start] + 1)
        best.append(lines)
    points = room - (photo + 6 + best[-1] * 12)
    whole = points // 12
    return points, -1 if whole < 0 else 0 if whole == 1 else whole


def check_payload(payload):
    require(type(payload) is tuple and len(payload) == 2, "payload")
    initial, frames = payload
    require(type(initial) is tuple and initial == (), "no fields")
    require(type(frames) is tuple and 8 <= len(frames) <= 48, "frames")
    before = bounded(payload)
    expected = []
    flat = []
    for frame in frames:
        require(type(frame) is tuple and len(frame) == 2, "frame")
        changes, items = frame
        require(type(changes) is tuple and changes == (), "no edits")
        require(type(items) is tuple and 8 <= len(items) <= 2048, "batch")
        flat.extend(items)
        row = []
        for item in items:
            require(integer(item), "item type or range")
            points = workload.score(item)
            decision = workload.post(points)
            require(integer(points) and integer(decision), "stage type or range")
            require((points, decision) == independent(item), ("line partition", item))
            row.append(decision)
        expected.append(tuple(row))
    require(1024 <= len(flat) <= 24000, "placement count")
    expected = tuple(expected)
    for _ in range(2):
        result = workload.special(payload)
        require(type(result) is tuple and len(result) == len(frames), "reply shape")
        for row in result:
            require(type(row) is tuple and all(map(integer, row)), "reply types")
        require(result == expected, "full ordered replies")
        bounded(result)
        require(repr(payload) == before, "changed input")
    return len(flat), len(set(flat)), len({item >> 18 for item in flat})


def examples():
    # At 16 columns the first two words exactly fill a line. The third wraps.
    # A 120-point picture, 6-point gap and two lines use 150 points.
    base = (0x378 << 23) | (120 << 9)
    small = tuple(base + n for n in (149, 150, 161, 162, 173, 174, 185, 186))
    require(tuple(map(workload.score, small)) == (-1, 0, 11, 12, 23, 24, 35, 36), "slack")
    want = (-1, 0, 0, 0, 0, 2, 2, 3)
    require(workload.special(((), (((), small * 16),) * 8)) == (want * 16,) * 8, "hand case")

    # All possible remaining depths, both column limits, a full ten-word caption,
    # and a change from unique placements to recurring shapes and back.
    unique = tuple((word << 23) + (24 << 9) + 120 for word in range(1, 9))
    shapes = ((1, 16, 1), (0xFFFFF_FFFFF, 16, 378), (0xFFFFF_FFFFF, 47, 378),
              (0x18F57, 23, 120))
    sweep = tuple((((words * 32 + cols - 16) * 512 + photo) * 512 + room)
                  for words, cols, photo in shapes for room in range(505))
    frames = (unique, sweep, small, small[::-1], sweep[::-1], small * 256, unique, sweep)
    check_payload(((), tuple(((), row) for row in frames)))


def word_pairs():
    # With 36 points for the caption and text, a single space can change
    # the decision from two body lines to a blank remainder.
    frames, expected = [], []
    for columns in range(16, 48):
        items, row = [], []
        for left in range(1, 16):
            for right in range(1, 16):
                item = workload._pack(((left, right), columns, 120, 162))
                require(item >> 23 == 16 * right + left, "word order")
                fits = left + 1 + right <= columns
                require(workload.score(item) == (24 if fits else 12), "word spacing")
                items.append(item)
                row.append(2 if fits else 0)
        frames.append(((), tuple(items)))
        expected.append(tuple(row))
    require(workload.special(((), tuple(frames))) == tuple(expected), "two-word captions")


def main():
    title = workload.label()
    require(type(title) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", title), "label")
    samples = []
    for seed in (1, 2):
        cases = workload.cases(seed)
        require(type(cases) is dict and tuple(cases) == ("ordinary", "adverse"), "streams")
        require(cases == workload.cases(seed), "seed replay")
        for name, payload in cases.items():
            total, unique, shapes = check_payload(payload)
            print(seed, name, total, "placements", unique, "distinct requests", shapes, "shapes")
        samples.append(cases)
    for name in ("ordinary", "adverse"):
        require(samples[0][name] != samples[1][name], "seed variation")
    require(workload.label() == title and samples[0] == workload.cases(1), "job isolation")
    examples()
    word_pairs()
    print("PASS pagination, bounds, deterministic inputs and complete ordered replies")


if __name__ == "__main__":
    main()
