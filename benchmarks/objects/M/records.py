"""A live score overlay for a fictional sixteen-seat rhythm arcade."""

from random import Random


def cases(seed: int):
    rng = Random(seed)
    seats = range(16)
    chart = f'Étude "Pulse" · {110 + int(rng.random() * 51)} BPM'
    bias = [int(rng.random() * 17) - 8 for _ in seats]
    scores = [0] * 16
    combos = [0] * 16
    perfects = [0] * 16
    last_rank = [0] * 16
    frames = []

    for note in range(1, 193):
        # Draw in seat order, independently of the current leaderboard.
        taps = []
        for i in seats:
            offset = bias[i] + int(rng.random() * 80) - int(rng.random() * 80)
            if abs(offset) > 64:
                combos[i] = 0
                taps.append((None, 0))
            else:
                combos[i] += 1
                if abs(offset) <= 20:
                    perfects[i] += 1
                points = 100 - abs(offset) + min(20, combos[i] // 4)
                scores[i] += points
                taps.append((offset, points))

        order = sorted(seats, key=lambda i: (-scores[i], -combos[i], i))
        leader = order[0]
        record = {
            "chart": chart,
            "note": note,
            "notes_left": 192 - note,
            "leader": f"p{leader + 1:02d}",
        }
        for rank, i in enumerate(order, 1):
            # Stable overlay bindings move together when seats trade places.
            key = f"p{i + 1:02d}."
            offset, points = taps[i]
            record[key + "rank"] = rank
            if last_rank[i] and last_rank[i] != rank:
                record[key + "move"] = last_rank[i] - rank
            last_rank[i] = rank
            record[key + "score"] = scores[i]
            record[key + "gap"] = scores[leader] - scores[i]
            record[key + "points"] = points
            record[key + "combo"] = combos[i]
            record[key + "perfects"] = perfects[i]
            record[key + "offset_ms"] = offset
            if combos[i] and combos[i] % 16 == 0:
                record[key + "flash"] = f"{combos[i]}× combo"
        frames.append(record)

    return {"rhythm-leaderboard": frames}
