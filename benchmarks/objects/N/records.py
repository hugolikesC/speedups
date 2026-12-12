"""Calendar hits from a fictional arts programme, one flat object per result."""

from datetime import datetime, timedelta
from random import Random


def _programme():
    # Weekday, start minute, length, title, category, space, seats, fee, extra fields.
    # A zero seat allocation denotes drop-in entry. Fees are in cents.
    return (
        (0, 0, 1440, "Walls of colour", "Exhibit", "Gallery", 0, 0,
         {"large_print": True, "audio_guide": "English / français"}),
        (0, 1110, 95, "Ciné-club — Reflets", "Film", "Screen room", 64, 700,
         {"sous-titres": "anglais", "format": "35 mm"}),
        (1, 630, 75, "Paper planets 🪐", "Workshop", "Studio", 18, 0,
         {"supplies": "Paper and ink included.\nBring a flat folder."}),
        (2, 720, 50, "Wind and paper", "Talk", "Forum", 52, 0,
         {"原題": "風と紙", "interpreted": True}),
        (2, 1200, 80, "Echo chamber", "Concert", "Lower hall", 72, 1200,
         {"seating": "Unreserved", "hearing_loop": True}),
        (3, 1395, 90, "Moonlit projection", "Film", "Dome", 36, 500,
         {"format": "360°", "captions": True}),
        (4, 990, 60, "رسم الضوء", "Workshop", "Studio", 12, 300,
         {"language": "العربية", "supplies": "Light boxes provided"}),
        (5, 0, 1440, "Garden trail", "Exhibit", "Courtyard", 0, 0,
         {"rain_plan": "Follow the covered route."}),
        (5, 840, 60, "Cafe\u0301 des idées", "Talk", "Forum", 30, 0,
         {"language": "français", "bring": "A reusable cup"}),
        (6, 660, 90, 'Print lab "Cut & Fold"', "Workshop", "Studio", 20, 400,
         {"supplies": "Use the trays marked A\\B.", "take_home_kit": True}),
    )


def _occurrence(monday, series, pick):
    day, minute, length, title, category, room, seats, fee, extras = series
    planned = monday + timedelta(days=day, minutes=minute)
    all_day = length == 1440
    change = pick(20)
    cancelled = change == 0
    moved = 1 <= change <= 3 and not all_day
    start = planned + timedelta(minutes=15) if moved else planned
    end = start + timedelta(minutes=length)
    when = {
        "start": start.date().isoformat() if all_day else start.isoformat(timespec="minutes"),
        "end": end.date().isoformat() if all_day else end.isoformat(timespec="minutes"),
        "all_day": all_day,
    }
    if moved:
        when["previous_start"] = planned.isoformat(timespec="minutes")

    what = {"title": title, "category": category} | extras
    place = {"space": room}
    if room == "Courtyard":
        place["outdoors"] = True
    else:
        place["floor"] = -1 if room == "Lower hall" else int(room == "Studio")
        place["step_free"] = room != "Lower hall"

    if cancelled:
        entry = {"status": "cancelled", "reason": "Space unavailable"}
    else:
        entry = {"status": "retimed" if moved else "scheduled", "fee_cents": fee}
        if seats:
            # Missing inventory feed, sold out and available are distinct states.
            draw = pick(6)
            left = None if draw == 0 else 0 if draw == 1 else 1 + pick(seats)
            entry["capacity"] = seats
            entry["places_left"] = left
            if left == 0:
                entry["waitlist"] = bool(pick(2))
            elif left is not None and left <= 4:
                entry["warning"] = "Limited availability"
        else:
            entry["drop_in"] = True
    return when, what, place, entry


def cases(seed: int):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    anchor = datetime(2044, 2, 1)
    monday = anchor - timedelta(days=anchor.weekday())
    programme = _programme()
    occurrences, results = [], []
    for week in range(10):
        start = monday + timedelta(weeks=week)
        selected = pick(len(programme))
        for i, series in enumerate(programme):
            hit = _occurrence(start, series, pick)
            occurrences.append(hit)
            when, what, place, entry = hit
            results.append(when | what | place | entry)
            if i == selected:
                # Opening entry details promotes the same fields without changing values.
                results.append(entry | what | when | place)

    # A second pass through the same search groups hits by space, then by date.
    occurrences.sort(key=lambda hit: (hit[2]["space"], hit[0]["start"]))
    for when, what, place, entry in occurrences:
        results.append(place | when | what | entry)
    return {"calendar-search": results}
