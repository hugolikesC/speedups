"""Reachability from saved checkpoints in a film review workflow."""

from random import Random


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected at least one frame and a nonnegative request count")

    rng = Random(seed)
    reels = min(rng.randint(2, 4), max(1, n // 48))
    steps = []
    checkpoints = []
    for reel in range(reels):
        start = len(steps)
        end = (reel + 1) * n // reels
        length = end - start
        checkpoints.append((start, start, end))
        if length > 1:
            margin = length // 3
            resume = rng.randrange(start + max(1, margin), end - margin)
            checkpoints.append((resume, start, end))

        for frame in range(start, end):
            moves = []
            if frame + 1 < end:
                moves.append(frame + 1)
                if rng.randrange(24) == 0:
                    moves.append(frame + 1)  # Flagging can also advance.
            if frame + 2 < end and rng.randrange(10) == 0:
                moves.append(frame + 2)
            if frame > start and rng.randrange(12) == 0:
                moves.append(frame - rng.randint(1, min(3, frame - start)))
            if rng.randrange(40) == 0:
                moves.append(frame)
            steps.append(tuple(moves))

    requests = []
    for _ in range(q):
        source, start, end = rng.choice(checkpoints)
        target = rng.randrange(n) if rng.randrange(8) == 0 else rng.randrange(start, end)
        requests.append((source, target))
    return tuple(steps), tuple(requests)
