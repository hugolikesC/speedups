"""Studio queue for shots that share animated background plates."""

from random import Random


def label():
    return "Animation render queue - shots with the longest wait"


def _scan(data):
    return data.count(b"P"), data.count(b"S"), data.count(b"V")


def _merge(left, right):
    return left[0] + right[0], left[1] + right[1], left[2] + right[2]


def _seconds(counts):
    # Pool of four workers per layer, using a fluid throughput estimate.
    proxy, shaded, volume = counts
    return (proxy + 4 * shaded + 12 * volume + 3) // 4


def _critical_path(shot, read):
    foreground, background, composite = shot
    return max(read(foreground), read(background)) + composite


def _minutes(seconds):
    return (seconds + 59) // 60


def direct(payload):
    shots, frames = payload
    replies = []
    for frame in frames:
        times = {layer: _seconds(_scan(data)) for layer, data in frame}
        order = sorted(shots, reverse=True, key=lambda shot: _minutes(
            max(times[shot[0]], times[shot[1]]) + shot[2]))
        replies.append((tuple(times.items()), tuple(shot[0] for shot in order[:2])))
    return tuple(replies)


def integrated(engine, payload):
    shots, frames = payload
    fields = dict.fromkeys((name for fg, bg, _ in shots for name in (fg, bg)), 0)
    sheets = {name: engine.documents(_scan, _merge).then(_seconds) for name in fields}
    rank = engine.watch(_critical_path, fields).then(_minutes).top(2)
    replies = []
    for frame in frames:
        times = {layer: sheets[layer].apply(data) for layer, data in frame}
        top = rank.apply(shots, times)
        replies.append((tuple(times.items()), tuple(shots[i][0] for i in top)))
    return tuple(replies)


def _export(rng):
    # Six seconds at 24 frames per second, with 32 tiles per picture.
    done = rng.randint(3, 18)
    return bytes(rng.choices(b".PSV", weights=(done, 2, 5, 1), k=144 * 32))


def _stream(rng, turnover):
    pairs = (("walk", "street"), ("run", "street"), ("dive", "reef"), ("rise", "reef"))
    shots = tuple((fg, bg, rng.randint(30, 150)) for fg, bg in pairs)
    names = tuple(dict.fromkeys(name for fg, bg in pairs for name in (fg, bg)))
    frames = []
    for poll in range(8):
        if poll == 0 or turnover:
            layers = {name: _export(rng) for name in names}
        else:
            # A worker group finishes one contiguous range on each active layer.
            for name in rng.sample(names, rng.randint(1, 3)):
                data = layers[name]
                length = 32 * rng.randint(8, 32)
                start = 32 * rng.randint(0, (len(data) - length) // 32)
                layers[name] = data[:start] + b"." * length + data[start + length:]
        frames.append(tuple(layers.items()))
    return shots, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
