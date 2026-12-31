"""Check the archive format, game rules and search scopes."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def valid_windows(data):
    games = []
    start = 0
    while start < len(data):
        end = data.find(b"\n", start)
        if end < 0:
            end = len(data)
        assert 1 <= end - start <= 35
        lanes = {ch: [] for ch in b"ABCDEFG"}
        wins = [0, 0]
        for turn, ch in enumerate(data[start:end]):
            assert ch in lanes and max(wins) < 4
            lane = lanes[ch]
            assert lane.count(0) < 3 and lane.count(1) < 3
            player = turn % 2
            lane.append(player)
            if lane.count(player) == 3:
                wins[player] += 1
        if end < len(data):
            assert max(wins) == 4
        games.append((start, end))
        start = end + 1

    windows = set(games)
    windows.add((0, len(data)))
    windows.update((0, left) for left, _ in games)
    for first in range(0, len(games), 6):
        group = games[first:first + 6]
        windows.add((group[0][0], group[-1][1]))
    return windows


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    data, requests = result
    assert type(data) is bytes and len(data) == n
    assert type(requests) is tuple and len(requests) == q
    windows = valid_windows(data)
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        l, r, word = request
        assert type(l) is int and type(r) is int and 0 <= l <= r <= n
        assert (l, r) in windows
        assert type(word) is bytes and 1 <= len(word) <= 64
        assert b"\n" not in word and word in data
    if n >= 127 and q >= 30:
        assert len({len(word) for _, _, word in requests}) > 1
        assert len({(l, r) for l, r, _ in requests}) > 1
    assert generate(seed, n, q // 2) == (data, requests[:q // 2])
    assert generate(seed, n, q) == result
    return data


if __name__ == "__main__":
    archives = set()
    for seed in (1, 17, 481):
        for n, q in ((1, 0), (1, 4), (2, 7), (22, 9), (127, 30)):
            check(seed, n, q)
        data = check(seed, 3000, 700)
        archives.add(data)
        boundary = data.index(b"\n")
        for n in (boundary, boundary + 1, boundary + 2):
            assert check(seed, n, 13) == data[:n]
    assert len(archives) == 3
    print("Archive and request checks passed.")
