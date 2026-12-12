"""Byte-for-byte checks for both writers and their editing sessions."""

from collections import Counter
import json

from stream import cases


def reference(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True,
                       allow_nan=False, separators=(",", ":")) + "\n").encode("ascii")


def compare(names, frames, factory):
    assert type(names) is tuple and 4 <= len(set(names)) == len(names) <= 800
    assert all(type(k) is str and len(k) <= 2048 for k in names)
    assert type(frames) is list and callable(factory)
    forward, backward = factory(names), factory(names)
    expected = [reference(names, frame) for frame in frames]
    saved = []
    for i, values in enumerate(frames):
        assert type(values) is tuple and len(values) == len(names)
        assert all(type(v) is str and len(v) <= 2048 for v in values)
        result = forward.encode(values)
        assert type(result) is bytes and result == expected[i]
        assert result.endswith(b"\n") and result.count(b"\n") == 1
        saved.append(result)
        # Interleave a different history in a second instance.
        other = backward.encode(frames[-1 - i])
        assert type(other) is bytes and other == expected[-1 - i]
    assert saved == expected
    return sum(map(len, saved))


def comments(frames):
    # Each visit changes a quoted passage and then toggles one thread.
    translations = (
        (" (current)", "Reply to comment {}", "Resolve comment {}", "Reopen comment {}"),
        (" (actuel)", "Répondre au commentaire {}", "Résoudre le commentaire {}",
         "Rouvrir le commentaire {}"),
        ("（現在の項目）", "コメント{}に返信", "コメント{}を解決", "コメント{}を再開"),
    )
    closed = set()
    for block in range(0, 120, 10):
        marker, reply, resolve, reopen = translations[(block // 30) % 3]
        for i in range(block, block + 9, 3):
            start, revised, toggled = frames[i:i + 3]
            position, = (j for j in range(0, 120, 3) if start[j].endswith(marker))
            n = position // 3 + 1
            assert start[position] != revised[position] == toggled[position]
            assert revised[position].endswith(marker)
            assert all(row[position + 1] == reply.format(n)
                       for row in (start, revised, toggled))
            action = reopen if n in closed else resolve
            assert start[position + 2] == revised[position + 2] == action.format(n)
            closed ^= {n}
            assert toggled[position + 2] == (reopen if n in closed else resolve).format(n)
        assert frames[block + 8] == frames[block + 9]


def editing(name, frames):
    changes = Counter()
    for old, new in zip(frames, frames[1:]):
        dirty = [i for i, pair in enumerate(zip(old, new)) if pair[0] != pair[1]]
        changes[len(dirty)] += 1
        if name == "comment-controls":
            if len(dirty) == 1:
                assert dirty[0] % 3 in (0, 2)  # Jump text or resolve toggle.
            if len(dirty) == 2:
                assert all(i % 3 == 0 for i in dirty)  # Moving focus.
    if name == "comment-controls":
        assert changes == {0: 12, 1: 72, 2: 32, 120: 3}
        comments(frames)
    else:
        assert changes == {32: 12, 64: 59}
        pairs = []
        for first in range(0, len(frames), 6):
            blank, filled = frames[first:first + 2]
            assert blank[::2] == filled[::2]
            source = filled[0].rsplit(" — ", 1)[1]
            target = filled[1].rsplit(" — ", 1)[1]
            assert source != target and target
            pairs.append((source, target))
            for row, values in enumerate(frames[first:first + 6]):
                for before, after in zip(values[::2], values[1::2]):
                    assert before.endswith(" — " + source)
                    assert after.endswith(" — " + (target if row else ""))
        assert ("Cafe\u0301", "Café") in pairs
        assert (r"Help\Start", r"Help\Quick start") in pairs
        assert ("{file}", "“{document}”") in pairs
    return dict(sorted(changes.items()))


def adversarial(factory):
    odd = ("", "\n", "é", "e\u0301", "\ue000", "😀", '"\\', "%s{slot}", "10", "2",
           "\x00\b\f\r\t", "\ud800", "\udc00", "\U00010000", "\ud800\udc00")
    for n in (4, 15, 16, 17, 31, 32, 33, 800):
        names = odd[:n] + tuple(f"field/{i}" for i in range(len(odd), n))
        names = names[1::2] + names[::2]
        order = sorted(range(n), key=names.__getitem__)
        initial = tuple(odd[(i + 5) % len(odd)] for i in range(n))
        edited = list(initial)
        for rank in (0, 15, 16, 31, 32, n - 1):
            if rank < n:
                edited[order[rank]] = 'new\0"\\\tline\n📖'
        edited[order[-1]] = "📝" * 2048
        equal = tuple((text + "x")[:-1] for text in edited)
        frames = [initial, tuple(edited), equal, ("",) * n, initial, equal]
        compare(names, frames, factory)

    # A long key, a long value and every ASCII control character.
    keys = ("漢" * 2048, "k", "Q", "a")
    controls = "".join(map(chr, range(32)))
    values = ("x" * 2048, controls, r"\u003c", "\x7f\u2028\u2029")
    compare(keys, [values, values[::-1], values], factory)


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks")
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and list(samples) == ["comment-controls", "replacement-preview"]
        for name, sample in samples.items():
            assert type(sample) is tuple and len(sample) == 3
            names, frames, factory = sample
            assert 40 <= len(frames) <= 200
            assert 1000 <= len(frames) * len(names) <= 30000
            total = compare(names, frames, factory)
            assert total < 4 * 1024**2
            counts = editing(name, frames)
            adversarial(factory)
            print(seed, name, total, "bytes, changes per transition", counts)


if __name__ == "__main__":
    main()
