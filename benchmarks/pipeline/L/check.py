"""Check the entire graph and compare raw JSON bytes after every edit."""

import json

from app import case, direct


def _value(value):
    if type(value) is int:
        assert -(10**18) <= value <= 10**18
    else:
        assert value is None or type(value) is str


def _validate(sample):
    assert type(sample) is tuple and len(sample) == 5
    initial, nodes, targets, names, frames = sample
    assert all(type(x) is tuple for x in (initial, nodes, targets, names))
    m, n = len(initial), len(nodes)
    assert 30 <= m <= 1200 and 150 <= n <= 2600
    assert 32 <= len(targets) == len(names) == len(set(names)) <= 180
    assert all(type(name) is str for name in names)
    assert all(type(i) is int and 0 <= i < m + n for i in targets)
    assert type(frames) is list and 70 <= len(frames) <= 160 and frames[0] == {}
    assert 20000 <= n * len(frames) <= 160000
    for value in initial:
        _value(value)
    for edit in frames:
        assert type(edit) is dict
        for p, value in edit.items():
            assert type(p) is int and 0 <= p < m
            _value(value)

    needed = set(targets)
    for j in reversed(range(n)):
        assert type(nodes[j]) is tuple and len(nodes[j]) == 2
        fn, parents = nodes[j]
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < m + j for p in parents)
        if m + j in needed:
            needed.update(parents)
    assert len(needed) == m + n


def _wire(names, output):
    rows = sorted(zip(names, output, strict=True))
    text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")


def _run(sample, edits):
    initial, nodes, targets, names, _ = sample
    preview = direct(initial, names)
    state = list(initial)
    retained, expected, answers = [], [], []
    for changes in edits:
        for index, value in changes.items():
            state[index] = value
        values = state.copy()
        for fn, parents in nodes:
            result = fn(*(values[p] for p in parents))
            _value(result)
            values.append(result)
        output = tuple(values[p] for p in targets)
        reference = _wire(names, output)
        sent = changes.copy()
        actual = preview.apply(sent)
        assert sent == changes and type(actual) is bytes and actual == reference
        retained.append(actual)
        expected.append(reference)
        answers.append(output)
    assert retained == expected
    return answers


def _history(answers, frames):
    # Ten article labels followed by their heading, across eight sections.
    for answer in answers:
        for start in range(0, len(answer), 11):
            count = sum(v is not None for v in answer[start:start + 10])
            heading = answer[start + 10]
            assert heading.endswith(f" ({count})") if count else heading is None
    for i in range(1, len(frames), 14):
        article = frames[i][3]
        slot = article + article // 10
        assert " [EN]" in answers[i + 1][slot]
        assert answers[i + 4] == answers[i + 5]  # Trailing whitespace.
        assert answers[i + 6][slot].endswith(" ★")
        assert answers[i + 8][slot] is not None  # Full search term.
        assert answers[i + 7] == answers[i + 9] and answers[i + 6] == answers[i + 10]
        assert not any(v and " ✎" in v for v in answers[i + 11])
        assert answers[i + 11][slot] == "› " + answers[i + 12][slot]
        assert len(frames[i + 13]) == 18

    churn = [sum(x != y for x, y in zip(a, b)) for a, b in zip(answers, answers[1:])]
    counts = (churn.count(0), sum(1 <= n <= 2 for n in churn), sum(n >= 25 for n in churn))
    assert all(counts)
    return counts


def _example(sample):
    # Canonically equivalent accents and width variants match.
    # The display must retain the spelling and punctuation of the draft.
    names = sample[3]
    title = 'Créer le guide ＡＰＩ "📚"'
    frames = [
        {},
        {0: 1, 1: "CRE\u0301ER LE GUIDE api", 2: 1, 3: 0, 4: 100,
         9: "  " + title + " ", 11: 1, 12: 94},
        {4: 101}, {2: 0}, {},
        {0: 2, 1: "Notebooks — Create", 10: None, 11: 0},
        {7: "  ノートブック  ", 8: "  Notebooks — Create  "}, {7: None},
    ]
    outputs = _run(sample, frames)
    expected = dict.fromkeys(names)
    expected["carnets"] = "Carnets (1)"
    expected["carnets/create"] = "› " + title + " ✎ ★"
    assert dict(zip(names, outputs[1])) == expected
    expected["carnets/create"] = "› " + title + " ✎"
    assert dict(zip(names, outputs[2])) == expected
    assert outputs[3] == outputs[4] == (None,) * len(names)
    expected["carnets"] = "ノートブック (1)"
    expected["carnets/create"] = "› Notebooks — Create [EN]"
    assert dict(zip(names, outputs[5])) == expected
    assert outputs[6] == outputs[5]
    expected["carnets"] = "Notebooks (1)"
    assert dict(zip(names, outputs[7])) == expected


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks")
    for seed in (1, 2):
        sample = case(seed)
        _validate(sample)
        answers = _run(sample, sample[4])
        counts = _history(answers, sample[4])
        _example(sample)
        print("Seed", seed, "passed", len(answers), "frames.",
              "Changes to 0, 1-2, or at least 25 rows", counts)


if __name__ == "__main__":
    main()
