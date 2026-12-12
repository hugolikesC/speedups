"""Six reproducible development streams. Each record is a fresh ordinary dict."""
from random import Random


def cases(seed):
    rng = Random(seed)
    temperatures, builds, labels = [], [], []
    inventory, votes, notes = [], [], []
    station = {f"rack-{j:03}": rng.randrange(-400, 900) for j in range(160)}
    stock = {f"item/{j:04}": 800 + rng.randrange(90) for j in range(80)}
    snippets = ['"heavy" rain', 'road A/B\\C', "☔ café", "東京", "عربي",
                "🌊🌊", "clear\tout", "A\nB", "Z\x01", "\u2028wind", "σύννεφο"]
    for i in range(144):
        # A sparse update, occasionally followed by a change in field order.
        if i % 5:
            station[f"rack-{rng.randrange(160):03}"] = rng.randrange(-400, 900)
        if i % 24 == 0:
            key = next(iter(station))
            station[key] = station.pop(key)
        temperatures.append(station.copy())

        # A distinct short event, changing fields according to the step.
        event = dict(sequence=i, branch="main", stage=("check", "build", "test")[i % 3],
                     start_ms=183108771 + i * 40000, runner=f"worker-{rng.randrange(24)}",
                     success=i % 29 != 0, warnings=rng.randrange(12), stopped=None,
                     changes=rng.randrange(1, 500), target="local", cache=bool(i % 2))
        if i % 3 == 0:
            event["report"] = f"run-{i}/check.json"
        if i % 29 == 0:
            event["error"] = "missing input"
        builds.append(event)

        # Escapes, non-ASCII labels and non-BMP values without normalization.
        labels.append({f"{snippets[j % 11]} {j}": rng.choice(snippets) + f" / {i}"
                       for j in range(i % 7, 32 + i % 7)})

        # Mostly unchanged keys and stock counts with periodic turnover.
        if i % 8 == 0:
            del stock[next(iter(stock))]
            stock[f"item/{i+90:04}"] = 899
        for _ in range(4):
            stock[rng.choice(list(stock))] -= 1
        inventory.append(stock.copy())

        # High-entropy signed numbers and no invariant order.
        columns = list(range(140))
        rng.shuffle(columns)
        votes.append({f"bucket_{j}": rng.randrange(-(1 << 63), 1 << 63) for j in columns})

        # Long prose values with only some replacements and occasional omissions.
        note = {f"section_{j}": (f"Review item {j}. " + "Follow up after next check. " * 17)
                for j in range(24)}
        note[f"section_{i % 24}"] = f"Closed after review {i}."
        if i % 3:
            del note["section_0"]
        notes.append(note)
    return {"station": temperatures, "builds": builds, "labels": labels,
            "inventory": inventory, "buckets": votes, "notes": notes}
