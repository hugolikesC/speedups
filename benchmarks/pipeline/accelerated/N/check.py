"""Check complete replies, layout assumptions and retained output bytes."""

import json

from stream import cases


def _reference(names, values):
    rows = sorted(zip(names, values))
    text = json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return (text + "\n").encode("ascii")


def _exercise(names, frames, factory):
    assert type(names) is tuple and names == tuple(sorted(set(names)))
    assert all(type(k) is str and len(k) <= 2048 for k in names)
    assert type(frames) is list
    before = frames.copy()
    forward = factory(names)
    alternate = tuple(f"other/%{i:03d}/é" for i in range(len(names)))
    backward = factory(alternate)
    expected = [_reference(names, v) for v in frames]
    kept = []
    for i, values in enumerate(frames):
        assert type(values) is tuple and len(values) == len(names)
        reply = forward.encode(values)
        assert type(reply) is bytes and reply == expected[i], i
        kept.append(reply)
        # A different layout, fresh strings and reverse order expose shared state.
        other = tuple((" " + v)[1:] if type(v) is str else v for v in frames[~i])
        again = backward.encode(other)
        assert type(again) is bytes and again == _reference(alternate, other), ~i
    fresh = factory(names)
    for v, want in zip(frames, expected):
        reply = fresh.encode(v)
        assert type(reply) is bytes and reply == want
    assert kept == expected and frames == before
    return sum(map(len, expected))


def _safe(v):
    return type(v) is str and all(" " <= c <= "~" and c not in '"\\' for c in v)


def _schema(name, values):
    for v in values:
        assert (v is None or (type(v) is str and len(v) <= 2048)
                or (type(v) is int and abs(v) <= 10**18))
    if name == "terminal-review":
        assert len(values) == 11 and all(map(_safe, values))
    else:
        assert len(values) == 100 and all(type(v) is str for v in values[:4])
        for j in range(4, 100, 6):
            row = values[j:j + 6]
            assert row == (None,) * 6 or tuple(map(type, row)) == (str, int, int, str, str, str)


def _study(name, sample):
    assert type(sample) is tuple
    names, frames, factory = sample
    assert callable(factory)
    assert 4 <= len(names) <= 800 and 40 <= len(frames) <= 200
    assert 1000 <= len(names) * len(frames) <= 30000
    for values in frames:
        _schema(name, values)
        if name == "terminal-review":
            start, end = map(int, values[4].split(":")[1].split("-"))
            column = values[8][start - 1:end]
            assert column and f"'cur.{column}'" in values[2]
        else:
            for j in range(4, len(values), 6):
                code, col, line, _, _, source = values[j:j + 6]
                if code is not None:
                    assert line > 0 and col > 0
                    token = source.split("\r\n")[1][col - 1:]
                    assert token.startswith('old."' if code == "Q115" else '"')
    size = _exercise(*sample)
    assert size < 4 * 1024**2
    deltas = [sum(x != y for x, y in zip(a, b)) for a, b in zip(frames, frames[1:])]
    if name == "terminal-review":
        assert len(set(frames)) == len(frames)
    else:
        assert 0 in deltas and max(deltas) > 40 and any(None in v for v in frames)
    distinct = [frames[0]] + [v for v, d in zip(frames[1:], deltas) if d]
    restores = sum(a == b for a, b in zip(distinct, distinct[2:]))
    print(f"{name}  {len(names)} labels, {len(frames)} frames, {size} bytes, "
          f"{sum(deltas)} changed slots, {deltas.count(0)} repeats, {restores} restores")


def _labels(n):
    # Raw label order can differ from the order of escaped tokens.
    special = ("", "\n", '"', "%s", "%(file)d", "A", "\\", "\x7f", "x" * 2048,
               "\ud800", "\U0001f4e6")
    return tuple(sorted(special + tuple(f"key{i}" for i in range(n - len(special)))))


def _probes(terminal, editor):
    alphabet = "".join(chr(i) for i in range(128) if _safe(chr(i)))
    assert len(alphabet) == 93
    blank = ("",) * 11
    first = ((alphabet * 23)[:2048], "null", "  ", "%s", "0") + blank[5:]
    second = first[:1] + ("NULL",) + first[2:]
    ascii_frames = [blank, first, tuple(list(first)), second, first[::-1], first, blank]
    for v in ascii_frames:
        _schema("terminal-review", v)
    _exercise(_labels(11), ascii_frames, terminal)

    controls = "".join(map(chr, range(32))) + '\x7f"\\\u2028\ud800-\udfff'
    header = (controls, "e\u0301", "é", "📦")
    empty = (None,) * 6
    row = ("null", -10**18, 10**18, "\n", "%s", "📦" * 2048)
    changed = ("null", 0, 1, "\\n", "%s", "📦" * 2048)
    initial = header + empty * 16
    active = header + row + empty * 15
    frames = [initial, active, tuple(list(active)), header + changed + empty * 15, active]
    # Follow a complete undo with a change at a different position.
    frames.extend([initial, active, initial, header + empty * 15 + changed])
    # Cycle through more than two versions of every finding before restoring the first.
    for i in range(5):
        frames.append(header + tuple(v for j in range(16)
                                     for v in ("Q", i, j, controls, "0", f"{i}%{j}")))
    frames.extend([active, initial, header[::-1] + empty * 16])
    for v in frames:
        _schema("editor-findings", v)
    _exercise(_labels(100), frames, editor)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and set(data) == {"terminal-review", "editor-findings"}
        assert data == cases(seed)
        for name, sample in data.items():
            print(f"seed {seed}", end="  ")
            _study(name, sample)
    _probes(data["terminal-review"][2], data["editor-findings"][2])
    print("Boundary and cache replacement checks passed")


if __name__ == "__main__":
    main()
