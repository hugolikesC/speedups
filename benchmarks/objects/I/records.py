"""Flat budget snapshots from a fictional open-studio event."""

from random import Random


# Starting assumptions in cents, with a short description of each offer.
_ITEMS = (
    ("Main hall", 125000, 0, "Access from 08:00 until close"),
    ("Café service", 18000, 575, "Coffee, tea and a pastry per guest"),
    ("Stage sound", 82000, 0, "Setup and sound check included"),
    ("Guest badges", 3200, 65, "Blank badges and clips"),
    ("Canopies", 64000, 0, "Four 3 × 3 m covers"),
    ("Seating", 14000, 180, "Includes delivery and collection"),
    ("Lighting", 53500, 0, "Warm white • dimmable"),
    ("Printed guides", 6900, 115, "Eight pages on recycled stock"),
    ("Posters", 13800, 0, 'Donated printing for "Open studio"'),
    ("Workshop kits", 8500, 290, "Shared materials and one sketch pad each"),
    ("Décor", 39000, 0, "Fabric panels and hanging rails"),
    ("Refreshments", 12500, 235, "Juice and sparkling water"),
    ("Wayfinding", 23500, 0, 'Front sign reads "Entrée"\nArrow points left'),
    ("Shuttle", 22500, 320, "Station → venue and return"),
    ("Recycling", 21000, 35, "Separate glass and paper collection"),
    ("Cleanup", 44000, 0, "After closing, before key return"),
)


def _forecast(line, guests):
    quoted = line["quote"]
    return line["fixed"] + guests * line["per_guest"] if quoted is None else quoted


def _snapshot(day, guests, lines, by_pressure=False):
    rows = [(item[0], dict(line, forecast=_forecast(line, guests)))
            for item, line in zip(_ITEMS, lines)]
    budget = sum(row["cap"] for _, row in rows)
    forecast = sum(row["forecast"] for _, row in rows)
    record = {
        "event": "Open studio — summer fair",
        "day": day,
        "guests": guests,
        "budget": budget,
        "forecast": forecast,
        "committed": sum(row["quote"] for _, row in rows if row["accepted"]),
        "deposits": sum(row.get("deposit", 0) for _, row in rows),
        "remaining": budget - forecast,
        "over_budget": forecast > budget,
    }
    if by_pressure:
        rows.sort(key=lambda pair: pair[1]["cap"] - pair[1]["forecast"])
    for name, fields in rows:
        for key, value in fields.items():
            record[f"{name}/{key}"] = value
    return record


def cases(seed: int) -> dict[str, list[dict]]:
    random = Random(seed).random

    def draw(size):
        return int(random() * size)

    guests = 165 + draw(41)
    lines = []
    for _, base, rate, _ in _ITEMS:
        fixed = (base * (90 + draw(21)) + 50) // 100
        estimate = fixed + rate * guests
        cap = (estimate * (97 + draw(7)) + 5000) // 10000 * 100
        lines.append(dict(fixed=fixed, per_guest=rate, cap=cap, quote=None, accepted=False))

    expired = {}
    frames = []
    for day in range(1, len(lines) + 6):
        if day > 1:
            guests += draw(11) - 5
        for i, line in enumerate(lines):
            if "expires" in line and day > line["expires"]:
                expired[i] = line["quote"]
                line["quote"] = None
                del line["round"], line["expires"], line["terms"]
        frames.append(_snapshot(day, guests, lines))

        # One new service per day. Over-cap offers can lapse for a day before
        # a replacement arrives. An accepted price stays fixed as attendance moves.
        for i, (name, _, _, terms) in enumerate(_ITEMS):
            line = lines[i]
            age = day - (i + 1)
            if age == 0:
                if name == "Main hall":
                    amount = line["cap"]
                elif name == "Posters":
                    amount = 0
                else:
                    amount = (_forecast(line, guests) * (92 + draw(23)) + 50) // 100
                line.update(quote=amount, round=1, expires=day + 2, terms=terms)
            elif age == 4 and i in expired:
                amount = (expired.pop(i) * (85 + draw(11)) + 50) // 100
                line.update(quote=amount, round=2, expires=day + 1, terms=terms)

        # The comparison view changes only the insertion order of the fields.
        frames.append(_snapshot(day, guests, lines))
        frames.append(_snapshot(day, guests, lines, by_pressure=True))
        for line in lines:
            if line.get("expires") != day:
                continue
            # The review panel accepts a final replacement even if over budget.
            if line["quote"] <= line["cap"] or line["round"] == 2:
                line.update(accepted=True, deposit=(line["quote"] + 2) // 4)
                del line["round"], line["expires"], line["terms"]
        frames.append(_snapshot(day, guests, lines, by_pressure=True))
    return {"event-budget": frames}
