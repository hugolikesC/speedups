"""Verify both live views, their data constraints and byte-for-byte JSON output."""
import json
from random import getstate

from stream import cases


def reference(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def verify(names, frames, factory):
    replies = [reference(names, v) for v in frames]
    retained = []
    first, other = factory(names), factory(names)
    for i, values in enumerate(frames):
        actual = first.encode(values)
        reverse = other.encode(frames[-1 - i])
        assert type(actual) is bytes and actual == replies[i]
        assert type(reverse) is bytes and reverse == replies[-1 - i]
        retained.append(actual)
    assert retained == replies
    return sum(map(len, replies))


def scalar(x):
    return ((type(x) is int and -(10**18) <= x <= 10**18)
            or (type(x) is str and len(x) <= 2048))


def counts(names, frames):
    assert names == tuple(f"B{b:02d}/T{t:02d}" for b in range(1, 13) for t in range(1, 21))
    assert len(frames) == 120
    for i, values in enumerate(frames):
        assert all(type(n) is int and 0 <= n <= 9 for n in values)
        if not i:
            continue
        steps = [y - x for x, y in zip(frames[i - 1], values)]
        if i % 8 == 0:
            assert set(steps) <= {0, 1}
        elif i % 8 == 4:
            assert set(steps) <= {-1, 0}
        elif i % 8 == 7:
            assert not any(steps)
        else:
            assert sum(map(abs, steps)) <= 36


def previews(names, frames):
    assert names == ("accession", "available", "branch", "collection", "excerpt",
                     "language", "pages", "shelf", "title", "year")
    known, languages = {}, {"en", "es", "fr", "ja", "ar"}
    branches = {f"B{i:02d}" for i in range(1, 13)}
    revisits = updates = 0
    for row in frames:
        book, count, branch, collection, text, lang, pages, shelf, title, year = row
        assert type(count) is int and 0 <= count <= 4
        assert lang in languages and branch in branches
        assert type(pages) is int and pages in range(24, 121, 4)
        assert type(year) is int and 2000 <= year <= 2025
        assert book == f"T{int(book[1:3]):02d}-{lang}" and 1 <= int(book[1:3]) <= 20
        assert shelf == f"FIC/{lang}/{book[1:3]}"
        assert all(type(s) is str and s for s in (title, collection, text))
        assert text.count("\n") == 1
        if book in known:
            old = known[book]
            assert row[2:] == old[2:] and old[1] - count in (0, 1)
            updates += old[1] != count
            revisits += 1
        known[book] = row
    assert known.keys() == {f"T{i:02d}-{lang}" for lang in languages for i in range(1, 21)}
    assert 20 <= revisits <= 60 and 0 < updates < revisits
    print(revisits, "revisits,", updates, "with a new count")


def replay(sample, validate):
    assert type(sample) is tuple and len(sample) == 3
    names, frames, factory = sample
    assert type(names) is tuple and len(names) == len(set(names)) and callable(factory)
    assert all(type(name) is str and scalar(name) for name in names)
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 4 <= len(names) <= 800 and 1000 <= len(names) * len(frames) <= 30_000
    assert all(type(v) is tuple and len(v) == len(names) and all(map(scalar, v)) for v in frames)
    validate(names, frames)
    size = verify(names, frames, factory)
    assert size < 4 * 1024 * 1024
    changed = [sum(x != y for x, y in zip(a, b)) for a, b in zip(frames, frames[1:])]
    print(len(names), "labels,", len(frames), "frames,", size, "bytes")
    if validate is counts:
        assert changed.count(0) == 15
        print(sum(changed), "count changes across", len(changed) * len(names),
              "slots, peak", max(changed))
    else:
        assert min(changed) > 0
        print(sum(n >= 8 for n in changed), "of", len(changed),
              "transitions changed at least 8 fields")


def boundaries(board, preview):
    # The first set has equal escaped widths. The second set includes a
    # surrogate pair and a different raw name with identical encoded bytes.
    for labels in (("é", "%s%bbb", 'abc"d', "a\nbcd", "\\abcd", "\ud800"),
                   ("a", "b", "%s", '"', "é", "\U0001f4da", "\ud83d\udcda", "x" * 2048)):
        rows = [tuple((i + step) % 10 for i in range(len(labels))) for step in range(10)]
        rows.extend([(9,) * len(labels), (0,) * len(labels), rows[0], rows[0]])
        verify(labels, rows, board)

    keys = tuple(sorted(("x" * 2048, "%d", "%s", "\\", '"', "\n", "é", "\ud800",
                         "\U0001f4da", "\ud83d\udcda")))
    row = ("T03-fr", 4, "B12", "e\u0301", '📚 "\\\\u1234"\n\x00',
           "fr", 44, "FIC/fr/03", "مساء", 2003)
    changes = [row]
    for i, value in enumerate(("T01-en", 0, "B03", "本" * 2048, "\udfff", "en",
                                10**18, "FIC/en/04", "%s\t∅", -(10**18))):
        changes.append(row[:i] + (value,) + row[i + 1:])
    changes.extend([row, tuple(list(row)), changes[2]])
    verify(keys, changes, preview)
    verify(keys[::-1], [v[::-1] for v in changes], preview)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    state = getstate()
    checks = {"j-loan-counts": counts, "j-edition-previews": previews}
    data = {seed: cases(seed) for seed in (1, 2)}
    for seed, streams in data.items():
        assert type(streams) is dict and list(streams) == list(checks)
        for name, sample in streams.items():
            assert sample[1] != data[3 - seed][name][1]
            print(seed, name)
            replay(sample, checks[name])
        assert streams == cases(seed)
    board, preview = data[1].values()
    boundaries(board[2], preview[2])
    assert getstate() == state
    print("All circulation, preview and exact JSON checks passed.")


if __name__ == "__main__":
    main()
