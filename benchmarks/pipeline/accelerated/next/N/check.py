"""Run from any directory with python3 -B -bb path/to/check.py."""

import json

from stream import cases


def _wire(names, values):
    rows = sorted(zip(names, values))
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def _safe(s):
    return type(s) is str and all(32 <= ord(c) <= 126 and c not in '"\\' for c in s)


def _scalar(v):
    return (v is None or (type(v) is int and abs(v) <= 10**18)
            or (type(v) is str and len(v) <= 2048))


def _compare(names, frames, factory):
    assert type(names) is tuple and tuple(sorted(set(names))) == names
    assert all(type(k) is str and len(k) <= 2048 for k in names)
    assert type(frames) is list and callable(factory)
    original = frames.copy()
    writer = factory(names)
    other_keys = tuple(f"alt/{i:02d}/%s/駅" for i in range(len(names)))
    reverse = factory(other_keys)
    kept = []
    for i, row in enumerate(frames):
        assert type(row) is tuple and len(row) == len(names) and all(map(_scalar, row))
        got = writer.encode(row)
        want = _wire(names, row)
        assert type(got) is bytes and got == want, i
        kept.append((got, want))
        # Equal text reconstructed from scratch, in an interleaved second layout.
        fresh = tuple((v + ".")[:-1] if type(v) is str else v for v in frames[~i])
        reply = reverse.encode(fresh)
        assert type(reply) is bytes and reply == _wire(other_keys, fresh), ~i
    repeat = factory(names)
    for row, (saved, want) in zip(frames, kept):
        reply = repeat.encode(row)
        assert type(reply) is bytes and reply == want == saved
    assert original == frames
    return sum(len(want) for _, want in kept)


def _seconds(text):
    h, m, s = map(int, text.split(":"))
    assert 0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60
    return h * 3600 + m * 60 + s


def _history(name, sample):
    assert type(sample) is tuple
    names, frames, _ = sample
    assert 4 <= len(names) <= 800 and 40 <= len(frames) <= 200
    assert 1000 <= len(names) * len(frames) <= 30000
    assert len(set(frames)) == len(frames)
    if name == "shuttle-sign":
        times = [_seconds(v[1]) for v in frames]
        assert sum(a > b for a, b in zip(times, times[1:])) == 1
        assert all((b - a) % 86400 == 10 for a, b in zip(times, times[1:]))
        for row, now in zip(frames, times):
            assert len(row) == 7 and all(map(_safe, row[:-1]))
            assert tuple(map(len, row[:-1])) == (2, 8, 5, 20, 3, 64)
            assert type(row[6]) is int and 0 <= row[6] <= 530
            assert (_seconds(row[2] + ":00") - now) % 86400 == row[6]
            assert row[5].startswith("Departing now.") == (row[6] == 0)
    else:
        times = [_seconds(v[0]) for v in frames]
        assert all(b - a == 12 for a, b in zip(times, times[1:]))
        pages = [v[1:] for v in frames]
        assert len(set(pages)) == 22
        assert sum(a == b for a, b in zip(pages, pages[7:])) == 122
        for row in frames:
            assert len(row) == 17 and _safe(row[0]) and type(row[-1]) is str
            for i in (1, 6, 11):
                en, fr, ja, level, line = row[i:i + 5]
                assert all(type(s) is str and s for s in (en, fr, ja))
                assert level in (1, 2, 3) and (line is None or type(line) is str)
    size = _compare(*sample)
    assert size < 4 * 1024**2
    delta = sum(x != y for a, b in zip(frames, frames[1:]) for x, y in zip(a, b))
    if name == "shuttle-sign":
        assert delta == (len(frames) - 1) * len(names)
    print(f"{name}  {len(frames)} frames, {len(names)} labels, {delta} changed slots, "
          f"{size} bytes")


def _edges(sign, terminal):
    special = ("", "\n", '"', "%(x)s", "A\\B", "Z" * 2048, "🚌")
    names = tuple(sorted(special))
    safe = "".join(chr(i) for i in range(128) if _safe(chr(i)))
    assert len(safe) == 93
    line = ("", safe, "00:00", " ' %s ", "1", (safe * 23)[:2048])
    rows = [line + (n,) for n in (-10**18, -1, 0, 9, 10, 10**18)]
    rows += [line[::-1] + (0,), rows[0]]
    assert all(_safe(v) for row in rows for v in row[:-1])
    _compare(names, rows, sign)

    keys = tuple(sorted(special + tuple(f"p{i}" for i in range(10))))
    rich = ("é", "e\u0301", "صباح", "\u2028", "\ud800", "🚌" * 2048, '\n"\\', "\\n",
            "\x00", "\x7f", 0, "0", None, "null", -10**18, 10**18)
    # Make two translations equal, then restore the original after cache eviction.
    page = ("23:59:59",) + rich
    twin = ("00:00:00", rich[1]) + rich[1:]
    frames = [page, twin, twin, ("00:00:01",) + rich, page]
    for i in range(20):
        frames.append((f"00:01:{i:02d}",) + tuple(f"{i}%/{k}" for k in range(16)))
    frames.extend([page, ("00:02:00",) + rich[::-1], twin, page])
    _compare(keys, frames, terminal)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions to run these checks")
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and set(data) == {"shuttle-sign", "concourse-notices"}
        assert data == cases(seed)
        for name, sample in data.items():
            print(f"seed {seed}", end="  ")
            _history(name, sample)
    _edges(data["shuttle-sign"][2], data["concourse-notices"][2])
    print("Boundary and eviction checks passed")


if __name__ == "__main__":
    main()
