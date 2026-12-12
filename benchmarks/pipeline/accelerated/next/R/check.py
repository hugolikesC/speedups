"""Check the model and compare full inspector replies to ordinary JSON."""
import json
import random
import re

from stream import cases


def require(ok, info):
    if not ok:
        raise AssertionError(info)


def reference(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True,
                       allow_nan=False, separators=(",", ":")) + "\n").encode("ascii")


def compare(names, frames, make):
    expected = [reference(names, frame) for frame in frames]
    saved = []
    left, right = make(names), make(names)
    for i, frame in enumerate(frames):
        reply = left.encode(frame)
        require(type(reply) is bytes and reply == expected[i], ("forward", i))
        saved.append(reply)
        j = len(frames) - i - 1
        other = right.encode(frames[j])
        require(type(other) is bytes and other == expected[j], ("reverse", j))
    require(saved == expected, "retained reply")
    return sum(map(len, saved))


def rotation(frames):
    require(len(frames[0]) == 144 and len(frames) == 151, "path dimensions")
    number = re.compile(r"-?(?:0|[1-9][0-9]*)\.[0-9]{3} pt")
    steps = len(frames) - 1
    for t, frame in enumerate(frames):
        require(all(type(v) is str and len(v) <= 2048 and number.fullmatch(v)
                    and v != "-0.000 pt" for v in frame), "coordinate text")
        coords = [int(v[:-3].replace(".", "")) for v in frame]
        points = list(zip(coords[::2], coords[1::2]))
        if not t:
            start = points
            for i in range(0, len(coords), 6):
                x, y, ix, iy, ox, oy = coords[i:i + 6]
                require((ix + ox, iy + oy) == (2 * x, 2 * y), "opposite handles")
        # The exact rotation obeys (steps - it) * current = (steps + it) * start.
        # Multiply the residual by (steps + it) to check each rounding interval.
        scale = steps * steps + t * t
        for (x, y), (a, b) in zip(points, start):
            real = steps * (x - a) + t * (y + b)
            imag = steps * (y - b) - t * (x + a)
            dx, dy = steps * real - t * imag, t * real + steps * imag
            require(-scale < 2 * dx <= scale and -scale < 2 * dy <= scale, ("turn", t))
    require(points == [(-b, a) for a, b in start], "final quarter turn")


def switches(frames):
    require(len(frames[0]) == 240 and len(frames) == 120, "layer dimensions")
    for t, frame in enumerate(frames):
        require(all(type(v) is int and v in (0, 1) for v in frame), "binary field")
        if t % 24 == 6:
            visible = [i for i, hidden in enumerate(frame[3::5]) if not hidden]
            require(len(visible) == 8 and visible[0] % 8 == 0
                    and visible[-1] == visible[0] + 7, "isolation")
            require(all(v == frames[t - 1][i] for i, v in enumerate(frame) if i % 5 != 3),
                    "isolation changed another control")
        elif t % 24 == 7:
            require(frame == frames[t - 2], "restore")
        elif t:
            prev = frames[t - 1]
            changed = [i for i, v in enumerate(frame) if v != prev[i]]
            require(t % 8 or not changed, "idle refresh")
            require(len({i % 5 for i in changed}) <= 1, "group edit")
            require(all(i % 5 >= 3 or not prev[5 * (i // 5) + 4] for i in changed),
                    "locked style changed")


def audit(sample, model):
    names, frames, make = sample
    n, f = len(names), len(frames)
    require(type(names) is tuple and len(set(names)) == n and 4 <= n <= 800, "names")
    require(all(type(s) is str and len(s) <= 2048 for s in names), "name bounds")
    require(names == tuple(sorted(names)), "natural display order")
    if model is switches:
        require(len(set(len(json.dumps(k)) for k in names)) == 1, "switch label width")
    require(type(frames) is list and 40 <= f <= 200 and 1000 <= n * f <= 30000, "size")
    require(all(type(v) is tuple and len(v) == n for v in frames), "frame")
    model(frames)
    size = compare(names, frames, make)
    require(size < 4 * 1024**2, "output limit")
    changes = sum(a != b for old, new in zip(frames, frames[1:]) for a, b in zip(old, new))
    repeats = sum(old == new for old, new in zip(frames, frames[1:]))
    print(f"{n} x {f}, {changes}/{n * (f - 1)} changes, {repeats} repeats, {size} bytes")


def edges(coordinates, toggles):
    # Different raw widths can still have a uniform escaped width.
    regular = ("?0", '"', "\\", "\n", "\t", "%%", "??")
    require(len(set(len(json.dumps(k)) for k in regular)) == 1, "escaped stride")
    # The supplementary character and its surrogate pair are distinct keys
    # with identical escaped forms. Keep their original ordering and values.
    uneven = ("bay-2", "bay-10", "\ud800", "\ue000", "\U0001f58c",
              "\ud83d\udd8c", "\x00", "x" * 2048)
    texts = ("0.000 pt", "-0.001 pt", "9.999 pt", "10.000 pt",
             "-100.000 pt", "1" + "0" * 2040 + ".125 pt")
    for keys in (regular, tuple(sorted(regular)), uneven, tuple(sorted(uneven))):
        bits = [tuple((mask >> j) & 1 for j in range(len(keys))) for mask in range(128)]
        bits.append((0,) * (len(keys) - 1) + (1,))
        compare(keys, bits + [bits[0], tuple(list(bits[0])), (1,) * len(keys)], toggles)
        frames = [tuple(texts[(i + j) % len(texts)] for i in range(len(keys)))
                  for j in range(len(texts))]
        compare(keys, frames + [frames[-1], frames[0]], coordinates)


def main():
    before = random.getstate()
    models = {"path-rotation": rotation, "layer-switches": switches}
    for seed in (1, 2):
        samples = cases(seed)
        require(type(samples) is dict and samples.keys() == models.keys(), "cases")
        require(samples == cases(seed), "determinism")
        for name, sample in samples.items():
            print(seed, name, end="  ")
            audit(sample, models[name])
        require(samples == cases(seed), "input mutation")
    edges(samples["path-rotation"][2], samples["layer-switches"][2])
    require(random.getstate() == before, "global randomness")
    print("All checks passed")


if __name__ == "__main__":
    main()
