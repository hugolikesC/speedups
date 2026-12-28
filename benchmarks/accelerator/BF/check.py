"""Check the inventory, complete frame replies and finite grade table."""

import re

import workload


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def integer(x):
    return type(x) is int and abs(x) < 2**63


def bounded(x):
    text = repr(x)
    require(text.isascii() and len(text) <= 2**20, "representation")


def inventory(item):
    missing = loans = 0
    for _ in range(5):
        item, digit = divmod(item, 8)
        required = digit % 2
        installed = (digit // 2) % 2
        loaner = digit // 4
        if required and not installed:
            if loaner:
                loans += 1
            else:
                missing += 1
    if missing:
        return -missing, 0
    return loans, (3, 2, 1, 1, 1, 1)[loans]


def direct(payload):
    require(type(payload) is tuple and len(payload) == 2, "payload")
    initial, frames = payload
    require(type(initial) is tuple and initial == (), "initial")
    require(type(frames) is tuple and 8 <= len(frames) <= 48, "frame count")
    bounded(payload)
    total = 0
    answers = []
    for frame in frames:
        require(type(frame) is tuple and len(frame) == 2, "frame")
        changes, items = frame
        require(type(changes) is tuple and not changes, "changes")
        require(type(items) is tuple and 8 <= len(items) <= 2048, "items")
        total += len(items)
        result = []
        for item in items:
            require(integer(item), "item")
            value = workload.score(item)
            grade = workload.post(value)
            require(integer(value) and integer(grade), "stage output")
            require((value, grade) == inventory(item), ("inventory", item))
            result.append(grade)
        answers.append(tuple(result))
    require(1024 <= total <= 24000, "total items")
    return tuple(answers)


def compare(got, expected):
    require(type(got) is tuple and len(got) == len(expected), "answer count")
    for i, (frame, correct) in enumerate(zip(got, expected)):
        require(type(frame) is tuple and all(map(integer, frame)), ("reply type", i))
        require(frame == correct, ("reply values", i))
    bounded(got)


def run(payload):
    expected = direct(payload)
    got = workload.special(payload)
    compare(got, expected)
    return got, expected


def edges():
    sample = (0, 1, 3, 5, 7, 45, 9, 13)
    require(tuple(map(workload.score, sample)) == (0, -1, 0, 1, 0, 2, -2, -1),
            "hand scores")
    expected = (3, 0, 3, 2, 3, 1, 0, 0)
    variants = (sample, tuple(x - 32768 for x in sample),
                tuple(x + 32768 for x in sample),
                tuple(x - (1 << 61) for x in sample))
    hand = (), tuple(((), row * 16) for row in variants * 2)
    compare(workload.special(hand), (expected * 16,) * 8)
    run(hand)

    # Two independent calls cover the full five-device domain within job budgets.
    for base in (0, 16384):
        frames = tuple(((), tuple(range(start, start + 2048)))
                       for start in range(base, base + 16384, 2048))
        run(((), frames))

    limits = (2**63 - 1, 1 - 2**63, 32767, 32768, -32768, -32769, -1, 0)
    run(((), tuple(((), limits * 16) for _ in range(8))))
    print("Hand cases, 32768 complete equipment codes and signed limits passed.")


def main():
    label = workload.label()
    require(type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label), "label")
    previous = {}
    saved = []
    for seed in (1, 2):
        cases = workload.cases(seed)
        require(type(cases) is dict and tuple(cases) == ("ordinary", "adverse"), "case order")
        require(workload.label() == label and cases == workload.cases(seed), "repeatability")
        for kind, payload in cases.items():
            got, expected = run(payload)
            if kind in previous:
                old, old_answers = previous[kind]
                require(payload != old and expected != old_answers, "seed variation")
            previous[kind] = payload, expected
            saved.append((got, expected))
            views = [frame[1] for frame in payload[1]]
            items = [x for view in views for x in view]
            require(all(0 <= x < 32768 for x in items), "raw equipment code")
            require({y for ys in got for y in ys} == {0, 1, 2, 3}, "grade coverage")
            print(seed, kind, len(views), "frames,", len(set(views)), "distinct frames,",
                  len(items), "items,", len(set(items)), "distinct codes")
    edges()
    for got, expected in saved:
        compare(got, expected)
    print("All typed replies, including retained answers, match fresh framing.")


if __name__ == "__main__":
    main()
