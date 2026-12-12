"""Check direct layout against fresh recursive evaluation after every edit."""

from random import Random

from workload import cases, special


def scalar(value):
    if type(value) is int:
        assert -(10**18) <= value <= 10**18
    else:
        assert value is None or (type(value) is str and len(value) <= 2048)


def field(i, value):
    scalar(value)
    if i == 0:
        assert 24 <= value <= 96
    elif i < 37:
        mode = (i - 1) % 6
        if mode == 3:
            assert value in ("left", "center", "right")
        elif mode == 5:
            assert type(value) is str and len(value) <= 8 and "\n" not in value
        else:
            lo, hi = {0: (0, 8), 1: (1, 2), 2: (0, 1), 4: (1, 4)}[mode]
            assert lo <= value <= hi
    elif (i - 37) % 3 == 0:
        assert type(value) is str and len(value) <= 256
    elif (i - 37) % 3 == 1:
        assert 0 <= value < 6
    else:
        assert value is None or 12 <= value <= 96


def evaluate(data, count, compute, page):
    memo, depths, reads = {}, {}, set()

    def read(i):
        assert type(i) is int and 0 <= i < len(data)
        reads.add(i)
        return data[i]

    def visit(q):
        assert type(q) is int and 0 <= q < count
        if q in memo:
            return memo[q]
        children = []

        def ask(p):
            assert type(p) is int and 0 <= p < q
            children.append(p)
            return visit(p)

        answer = compute(q, read, ask)
        scalar(answer)
        memo[q] = answer
        depths[q] = 1 + max((depths[p] for p in children), default=0)
        assert depths[q] <= 24
        return answer

    output = tuple(map(visit, page))
    del visit
    return output, len(memo), max(depths.values(), default=0), reads


def compare(sample, frames):
    initial, count, compute, _ = sample
    preview = special(initial, count, compute)
    data = list(initial)
    returned, expected, accessed = [], [], []
    reached = depth = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        edits, page = frame
        assert type(edits) is dict and type(page) is tuple and len(page) <= 200
        for i, x in edits.items():
            assert type(i) is int and 0 <= i < len(data)
            field(i, x)
            data[i] = x
        answer, size, level, reads = evaluate(data, count, compute, page)
        sent = edits.copy()
        got = preview.apply(sent, page)
        assert sent == edits and type(got) is tuple
        sent.clear()
        for a, b in zip(got, answer, strict=True):
            assert type(a) is type(b) and a == b
        returned.append(got)
        expected.append(answer)
        accessed.append(reads)
        reached += size
        depth = max(depth, level)
    assert returned == expected
    return returned, reached, depth, accessed


def session(seed, sample):
    assert type(sample) is tuple and len(sample) == 4
    initial, count, compute, frames = sample
    assert type(initial) is tuple and len(initial) == 253
    assert type(count) is int and count == 798 and callable(compute)
    for i, x in enumerate(initial):
        field(i, x)
    assert type(frames) is list and 60 <= len(frames) <= 160
    requests = sum(len(page) for _, page in frames)
    assert 2000 <= requests <= 20000
    results, reached, depth, reads = compare(sample, frames)
    assert reached <= 80000

    # The final footnote uses an override until its ruler is consulted.
    late = results[-14:]
    assert 36 not in reads[-13] and 36 in reads[-10]
    assert late[0] == late[1]
    assert late[2] == late[5] == late[11] == ()
    assert late[4][-2].endswith(" [more]") and late[6][-2].endswith(" →")
    assert late[6][-4:-1] == late[7][-4:-1] and late[7][-1] == 2 * late[6][-1]
    assert late[8] == (late[9][-4],)
    assert late[12][-2].endswith(" †") and late[13][-2] == late[12][-2].upper()
    print(seed, len(frames), "frames,", requests, "requests,", reached, "reached,", depth, "deep")


def examples(sample):
    text = "alpha beta gamma delta"
    base = {0: 48, 1: 0, 2: 1, 3: 0, 4: "left", 5: 4, 6: "…",
            37: "  alpha\tbeta   gamma\ndelta ", 38: 0, 39: 12}
    pages = [
        (base, tuple(range(6, 17))),
        ({6: " →"}, ()), ({5: 1}, (11, 12, 13, 14, 11)),
        ({2: 2}, (7, 12)), ({1: 4, 0: 72}, (0, 7)),
        ({39: None}, (7, 11, 12)), ({37: " "}, (11, 13, 14)),
        ({37: "abcdefghijklmnop", 39: 12, 6: "…"}, (8, 11)),
        ({37: "abc def ghi jkl", 6: " [x]"}, (11,)),
        ({37: "alpha beta", 4: "center"}, (11,)), ({4: "right"}, (11,)),
    ]
    answers = compare(sample, pages)[0]
    raw = "alpha beta\ngamma delta"
    assert answers == [
        (text, 12, raw, 2, 0, raw, 2, "alpha beta", "gamma delta", None, None),
        (), ("alpha beta →", 1, "alpha beta →", None, "alpha beta →"),
        (12, 2), (32, 12), (32, text, 2), ("", "", None),
        ("abcdefghijkl\nmnop", "abcdefghijk…"), ("abc def [x]",), (" alpha beta",), ("  alpha beta",),
    ]


def mixed(seed, sample):
    rng = Random(seed)
    questions = list(range(sample[1]))
    rng.shuffle(questions)
    sweep = [({}, tuple(questions[i:i + 180])) for i in range(0, len(questions), 180)]
    plan = list(sweep)
    for i in range(48):
        row = 37 + 3 * rng.randrange(72)
        sid = rng.randrange(6)
        style = 1 + 6 * sid
        changes = {row: rng.choice(("", "ß" * 256, "é e\u0301\t作品", "word " * 40)),
                   row + 1: sid, row + 2: rng.choice((None, 12, 52)), 0: rng.randint(24, 96),
                   style: rng.randrange(9), style + 1: rng.randint(1, 2), style + 2: i % 2,
                   style + 3: rng.choice(("left", "center", "right")),
                   style + 4: rng.randint(1, 4), style + 5: rng.choice(("…", " [read]", " +"))}
        order = list(changes.items())
        rng.shuffle(order)
        page = tuple(rng.choices(questions, k=rng.choice((0, 1, 27, 200))))
        plan.append((dict(order), page))
    compare(sample, plan + sweep)


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks")
    for seed in (1, 2):
        cases_for_seed = cases(seed)
        assert type(cases_for_seed) is dict and list(cases_for_seed) == ["catalogue-line-preview"]
        sample = cases_for_seed["catalogue-line-preview"]
        session(seed, sample)
        examples(sample)
        mixed(seed, sample)
    print("Layout examples and shuffled edit checks passed.")


if __name__ == "__main__":
    main()
