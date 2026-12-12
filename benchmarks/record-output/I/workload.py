"""Generated snapshots of a tournament scoreboard and a live running race."""

from copy import deepcopy
from random import Random


def _finished(left, right):
    return max(left, right) == 30 or (max(left, right) >= 21 and abs(left - right) >= 2)


def _courts(seed):
    rng = Random(seed)
    clubs = ("Gulls", "Kites", "Owls", "Ravens", "Robins", "Storks", "Swifts", "Wrens")
    pairs = [f"{club} {number}" for club in clubs for number in range(1, 7)]
    rng.shuffle(pairs)

    # Each hall has six active courts and two waiting for a fixture.
    scores = []
    for _ in range(24):
        left = rng.randint(1, 20)
        right = max(1, min(20, left + rng.randint(-5, 5)))
        scores.append((left, right, rng.randrange(2)))
    due = [rng.randint(1, 13) for _ in scores]

    # The first scorer posts a point to the wrong side, undoes it, then corrects it.
    scores[0] = (20, 20, 0)
    corrections = {3: (21, 20, 0), 6: (20, 20, 0), 7: (20, 21, 1)}
    due[0] = 16

    versions = {}
    frames = []
    for second in range(24):
        if second in corrections:
            scores[0] = corrections[second]
        for i, (a, b, _) in enumerate(scores):
            if second == due[i] and not _finished(a, b):
                side = rng.randrange(2)
                scores[i] = (a + 1 - side, b + side, side)
                due[i] = second + rng.randint(6, 16)

        table = {}
        values = {0: {"status": "waiting"}}
        for i in range(32):
            name = f"Hall {'ABCD'[i % 4]} · Court {i // 4 + 1}"
            if i >= len(scores):
                table[name] = 0
                continue
            a, b, server = scores[i]
            # Club pairs stay fixed per court. Restoring a score restores its ID.
            version = versions.setdefault((i, a, b, server), len(versions) + 1)
            done = _finished(a, b)
            table[name] = version
            values[version] = {
                "status": "final" if done else "live",
                "pairs": pairs[2 * i:2 * i + 2],
                "points": [a, b],
                "server": None if done else server,
            }
        frames.append((table, values))
    return frames


def _race(seed):
    rng = Random(seed)
    runners = range(96)
    target = [rng.randint(365, 410) for _ in runners]
    speed = [rng.randint(375, 400) for _ in runners]
    distance = [0 for _ in runners]

    frames = []
    for tick in range(1, 25):
        for i in runners:
            # Move a quarter of the way toward cruising speed, then vary the stride.
            speed[i] = (3 * speed[i] + target[i] + 2) // 4 + rng.randint(-9, 9)
            distance[i] += 5 * speed[i]
        order = sorted(runners, key=lambda i: (-distance[i], i))
        leader = distance[order[0]]
        table, values = {}, {}
        for place, i in enumerate(order, 1):
            version = (tick - 1) * len(runners) + i
            table[f"Place {place:02d}"] = version
            values[version] = {
                "bib": 101 + i,
                "elapsed_s": 5 * tick,
                "distance_cm": distance[i],
                "gap_cm": leader - distance[i],
                "pace_s_per_km": (100000 + speed[i] // 2) // speed[i],
            }
        frames.append((table, values))

        # Withdraw the provisional one-minute board. The race clock keeps running.
        if tick == 12:
            frames.append(deepcopy(frames[-2]))
    return frames


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    """Build independent whole-board streams from a deterministic draw."""
    return {"badminton-courts": _courts(seed), "race-standings": _race(seed)}
