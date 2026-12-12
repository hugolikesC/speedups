"""Verify both JSON replies and the connection between deals and standings."""

import json

if __package__:
    from .stream import cases
else:
    from stream import cases


def _wire(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def _compare(names, frames, factory):
    writer = factory(names)
    other = factory(names[::-1])
    saved = []
    for values in frames:
        expected = _wire(names, values)
        a = writer.encode(values)
        b = other.encode(values[::-1])
        assert type(a) is type(b) is bytes and a == b == expected
        saved.append((a, b, expected))
    assert all(a == b == expected for a, b, expected in saved)
    return sum(len(a) for a, _, _ in saved)


def _check(sample):
    names, frames, factory = sample
    assert type(names) is tuple and len(set(names)) == len(names)
    assert 4 <= len(names) <= 800 and all(type(n) is str and len(n) <= 2048 for n in names)
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 1000 <= len(names) * len(frames) <= 30000
    assert all(type(row) is tuple and len(row) == len(names) for row in frames)
    size = _compare(*sample)
    assert size < 4 * 1024**2
    changed = sum(x != y for a, b in zip(frames, frames[1:]) for x, y in zip(a, b))
    print(f"{len(names)} fields, {len(frames)} frames, {size} bytes, "
          f"{changed}/{len(names) * (len(frames) - 1)} fields changed")


def _clubs(frame):
    assert all(type(v) is str and 0 < len(v) <= 2048 and v.isascii()
               and v.isprintable() and '"' not in v and '\\' not in v for v in frame)
    by_name, ranks = {}, []
    for i in range(0, len(frame), 4):
        name, last, points, record = frame[i:i + 4]
        w, d, lost = map(int, record.split("-"))
        score = 2 * w + d
        assert points == str(score) + (" pt" if score == 1 else " pts")
        by_name[name] = (w, d, lost, last)
        ranks.append((-score, -w, name))
    assert len(by_name) == 32 and ranks == sorted(ranks)
    return by_name


def _tournament(deals, standings):
    assert len(deals) == 48 and len(standings) == 97
    for board in deals:
        assert len(board) == 32 and all(type(n) is int and 0 <= n <= 9 for n in board)
        assert all(x + y == 9 for x, y in zip(board[::2], board[1::2]))

    before = _clubs(standings[0])
    roster = sorted(before)
    assert set(before.values()) == {(0, 0, 0, "-")}
    played = set()
    for turn in range(6):
        # Recover the rotating seats directly from the round number.
        seats = roster[:1] + [roster[1 + (i - turn) % 31] for i in range(31)]
        totals = tuple(map(sum, zip(*deals[8 * turn:8 * turn + 8])))
        remaining = {}
        for t in range(16):
            a, b = seats[t], seats[31 - t]
            pair = frozenset((a, b))
            assert pair not in played
            played.add(pair)
            first, second = totals[2 * t:2 * t + 2]
            if (turn + t) % 2:
                first, second = second, first
            remaining[pair] = ((a, first), (b, second))

        for frame in standings[16 * turn + 1:16 * turn + 17]:
            after = _clubs(frame)
            changed = frozenset(n for n in roster if before[n] != after[n])
            for name, tricks in remaining.pop(changed):
                w, d, lost, _ = before[name]
                other = 72 - tricks
                mark = "D" if tricks == other else ("W" if tricks > other else "L")
                assert after[name] == (w + (mark == "W"), d + (mark == "D"),
                                       lost + (mark == "L"), f"{mark} {tricks}-{other}")
            before = after
        assert not remaining
        assert sum(2 * w + d for w, d, _, _ in before.values()) == 32 * (turn + 1)


def _edges(digits, text):
    # Equal widths after escaping, with a different raw ordering.
    labels = ("é", "\n1234", "ZZZZZZ", ",0]abc", "%d%w%x", "Ω", "\ud800", '"abcd', "\\abcd", "000000")
    values = tuple(range(10))
    _compare(labels, [values, (0,) * 10, (9,) * 10, values[::-1], values], digits)
    safe = "".join(chr(i) for i in range(32, 127) if i not in (34, 92))
    labels = ("🏆", "\ud83c\udfc6", "quote\"", "\0\n", "a" * 2048)
    values = (safe, "", "%(club)s", "1" * 2048, "null")
    _compare(labels, [values, values[::-1], values, values], text)


def main():
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and set(data) == {"deal-board", "club-standings"}
        assert data == cases(seed)
        board, ladder = data["deal-board"], data["club-standings"]
        _tournament(board[1], ladder[1])
        for name, sample in data.items():
            print(f"seed {seed} {name}", end="  ")
            _check(sample)
    _edges(board[2], ladder[2])
    print("scores, ranks, escaped labels and retained bytes passed")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    main()
