"""Six synthetic development profiles for whole-document summaries."""
from random import Random

PROFILES = ("typing-burst", "rolling-log", "sensor-patches",
            "tile-reorder", "draft-undo", "fresh-buffers")
COUNT = 52
SPACE = b" \t\r\n\v\f"


def lines(data):
    rows = data.split(b"\n")
    return len(data), len(rows) - 1, len(rows[0]), len(rows[-1]), max(map(len, rows))


def join_lines(a, b):
    return (a[0] + b[0], a[1] + b[1],
            a[2] if a[1] else a[2] + b[2], b[3] if b[1] else a[3] + b[3],
            max(a[4], b[4], a[3] + b[2]))


def endings(data):
    return len(data), data.count(b"\n"), data.count(b"\r\n"), data[:1], data[-1:]


def join_endings(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2] + (a[4] == b"\r" and b[3] == b"\n"),
            a[3] or b[3], b[4] or a[4])


def sensors(data):
    return len(data), sum(data), min(data, default=256), max(data, default=-1)


def join_sensors(a, b):
    return a[0] + b[0], a[1] + b[1], min(a[2], b[2]), max(a[3], b[3])


def runs(data):
    changes = sum(x != y for x, y in zip(data, data[1:]))
    return changes + bool(data), data[:1], data[-1:]


def join_runs(a, b):
    same = a[2] == b[1] and a[0] > 0 and b[0] > 0
    return a[0] + b[0] - same, a[1] or b[1], b[2] or a[2]


def words(data):
    return (len(data), len(data.split()), bool(data) and data[0] not in SPACE,
            bool(data) and data[-1] not in SPACE)


def join_words(a, b):
    return (a[0] + b[0], a[1] + b[1] - (a[3] and b[2]),
            a[2] if a[0] else b[2], b[3] if b[0] else a[3])


def markers(data):
    return data.count(b"\x00"), data.count(b"\xff"), data.count(b"\n")


def join_markers(a, b):
    return a[0] + b[0], a[1] + b[1], a[2] + b[2]


def cases(seed):
    rng = Random(seed)
    draw = rng.randrange
    alphabet = b"  abcdefghijklmnopqrstuvwxyz ABCDEFGHIJKLMNOPQRSTUVWXYZ  0123456789.\n"
    translation = bytes(alphabet[i % len(alphabet)] for i in range(256))

    def text(n):
        return rng.randbytes(n).translate(translation)

    current = text(26500)
    typing = [current]
    cursor = 11000 + draw(4000)
    for i in range(1, COUNT):
        cursor = min(len(current), max(0, cursor + draw(-50, 51)))
        chunk = text(900 if i % 17 == 0 else draw(32))
        current = current[:cursor] + chunk + current[cursor + draw(17):]
        cursor += len(chunk)
        typing.append(current)

    current = text(29700).replace(b"\n", b"\r\n")
    rolling = [current]
    for i in range(1, COUNT):
        packet = text(4800 if i % 13 == 0 else 80 + draw(760)).replace(b"\n", b"\r\n")
        current = (current + packet)[-(27000 + draw(4300)):]
        rolling.append(current)

    grid = bytearray(rng.randbytes(32768))
    patches = [bytes(grid)]
    for i in range(1, COUNT):
        for _ in range(2 + draw(15)):
            grid[draw(len(grid))] = draw(256)
        if i % 8 == 4:
            p = draw(len(grid) - 800)
            grid[p:p+640] = rng.randbytes(512 + draw(384))
        patches.append(bytes(grid))

    def tile():
        return b"".join(bytes((draw(16),)) * 32 for _ in range(16))

    palette = [tile() for _ in range(17)]
    tiles = [rng.choice(palette) for _ in range(44)]
    reorder = [b"".join(tiles)]
    for i in range(1, COUNT):
        p = draw(len(tiles) - 5)
        moved = tiles[p:p+5]
        del tiles[p:p+5]
        dest = draw(len(tiles) + 1)
        tiles[dest:dest] = moved
        if i % 6 == 2:
            tiles.append(tile())
        if i % 6 == 5:
            tiles.pop(draw(len(tiles)))
        reorder.append(b"".join(tiles))

    undo, base = [], text(25000)
    while len(undo) < COUNT:
        p = draw(len(base) - 2100)
        minor = base[:p] + text(12) + base[p+10:]
        major = minor[:p] + text(1500 + draw(400)) + minor[p+1700:]
        for doc in (base, minor, major, minor, major, major):
            if len(undo) < COUNT:
                undo.append(bytes(bytearray(doc)))
        base = major

    current = rng.randbytes(27120)
    fresh = [current]
    for i in range(1, COUNT):
        if i % 4:
            current = rng.randbytes(21000 + draw(14500))
        else:
            p = draw(len(current) - 32)
            current = current[:p] + rng.randbytes(32) + current[p+32:]
        fresh.append(current)

    return dict(zip(PROFILES, ((lines, join_lines, typing), (endings, join_endings, rolling),
                               (sensors, join_sensors, patches), (runs, join_runs, reorder),
                               (words, join_words, undo), (markers, join_markers, fresh)), strict=True))
