"""Choose animation previews to start for the next review screening."""

from itertools import chain
from random import Random


def label():
    return "Dispatch animation previews for the next screening"


def _layer(rng):
    # Frames left to bake and estimated seconds per frame.
    return rng.choice((0, 48, 72, 96, 120, 144, 180)), rng.randint(3, 13)


def _scene(rng, layers):
    base, overlay = rng.sample(range(len(layers)), 2)
    return base, overlay if rng.randrange(2) else None


def _shot(rng, scenes):
    return (rng.randrange(len(scenes)), rng.choice((48, 72, 96, 120, 144, 168, 192)),
            rng.randint(3, 14), rng.randint(1, 3))


def _stream(rng, turnover):
    layers = tuple(_layer(rng) for _ in range(24))
    scenes = tuple(_scene(rng, layers) for _ in range(18))
    shots = tuple(_shot(rng, scenes) for _ in range(144))
    queue = rng.sample(range(len(shots)), 96)
    frames = []
    for revision in range(24):
        if revision == 0:
            layer_ids = scene_ids = shot_ids = ()
        elif turnover:
            queue = rng.sample(range(len(shots)), rng.randint(80, 120))
            layer_ids = rng.sample(range(len(layers)), 12)
            scene_ids = rng.sample(range(len(scenes)), 9)
            shot_ids = rng.sample(queue, len(queue) // 2)
        else:
            if revision % 5 == 0:
                shot = queue.pop(rng.randrange(len(queue)))
                queue.insert(rng.randrange(len(queue) + 1), shot)
            layer_ids = rng.sample(range(len(layers)), rng.randrange(2))
            scene_ids = rng.sample(range(len(scenes)), rng.randrange(2))
            shot_ids = rng.sample(queue, rng.randrange(4))
        frames.append((tuple((i, _layer(rng)) for i in layer_ids),
                       tuple((i, _scene(rng, layers)) for i in scene_ids),
                       tuple((i, _shot(rng, scenes)) for i in shot_ids),
                       tuple(queue)))
    return (8, layers, scenes, shots), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _delivery(seconds):
    # One minute to encode, then a screening-room delivery every five minutes.
    return (seconds + 60 + 299) // 300


def _priority(delivery):
    # Reserve the tightest on-time starts first. Fill spare slots with near misses.
    return delivery if delivery <= 6 else -delivery


def direct(payload):
    (lanes, initial_layers, initial_scenes, initial_shots), frames = payload
    layers, scenes, shots = list(initial_layers), list(initial_scenes), list(initial_shots)
    replies = []

    def priority(shot_id):
        scene, length, draw, composite = shots[shot_id]
        seconds = max(background[scene], length * draw) + length * composite
        return _priority(_delivery(seconds))

    for layer_edits, scene_edits, shot_edits, queue in frames:
        for rows, edits in ((layers, layer_edits), (scenes, scene_edits), (shots, shot_edits)):
            for i, record in edits:
                rows[i] = record
        bake = [left * rate for left, rate in layers]
        background = [bake[base] if overlay is None else max(bake[base], bake[overlay])
                      for base, overlay in scenes]
        replies.append(tuple(sorted(queue, key=priority, reverse=True)[:lanes]))
    return tuple(replies)


def integrated(engine, payload):
    (lanes, layers, scenes, shots), frames = payload
    scene_start = len(layers)
    shot_start = scene_start + len(scenes)
    initial = tuple(chain.from_iterable(chain(layers, scenes, shots)))

    def compute(q, read, ask):
        # Two scalar inputs per background layer and per scene.
        if q < scene_start:
            left = read(2 * q)
            return left * read(2 * q + 1) if left else 0
        if q < shot_start:
            base = ask(read(2 * q))
            overlay = read(2 * q + 1)
            return base if overlay is None else max(base, ask(overlay))
        # Four inputs per shot. Background and foreground run in parallel.
        pos = 2 * shot_start + 4 * (q - shot_start)
        background = ask(scene_start + read(pos))
        length = read(pos + 1)
        return max(background, length * read(pos + 2)) + length * read(pos + 3)

    estimates = engine.queries(initial, shot_start + len(shots), compute)
    dispatch = engine.map(_delivery).then(_priority).top(lanes)
    replies = []
    for layer_edits, scene_edits, shot_edits, queue in frames:
        edits = {}
        for start, width, changes in ((0, 2, layer_edits), (2 * scene_start, 2, scene_edits),
                                      (2 * shot_start, 4, shot_edits)):
            for i, record in changes:
                pos = start + width * i
                for offset, value in enumerate(record):
                    edits[pos + offset] = value
        requests = tuple(shot_start + i for i in queue)
        seconds = estimates.apply(edits, requests)
        positions = dispatch.apply(seconds)
        replies.append(tuple(queue[i] for i in positions))
    return tuple(replies)
