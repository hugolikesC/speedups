"""Pick the next five jobs from a public library's floor service plan."""

import re
from random import Random


_TAG = (r"\bPREP\[(LABEL|HOLD|ROOM) ([1-9][0-9]?) by "
        r"([01][0-9]|2[0-3]):([0-5][0-9]) at (F[1-6]-[0-9]{2})\]")
_LIMIT = 5


def label():
    return "Library floor service - five jobs to prepare next"


def _latest_start(details):
    kind, amount, hour, minute = details
    count = int(amount)
    if kind == "LABEL":
        duration = 4 + 2 * ((count + 7) // 8)
    elif kind == "HOLD":
        duration = 3 + 2 * count
    else:
        duration = 8 + (count + 1) // 2
    return 60 * int(hour) + int(minute) - duration


def _priority(start):
    # An earlier quarter-hour needs a higher priority.
    return -(start // 15)


def direct(payload):
    find = re.compile(_TAG).finditer

    def priority(match):
        return _priority(_latest_start(match.group(1, 2, 3, 4)))

    replies = []
    for document in payload:
        leaders = sorted(find(document), key=priority, reverse=True)[:_LIMIT]
        replies.append(tuple((m.start(), m.end(), m[5]) for m in leaders))
    return tuple(replies)


def integrated(engine, payload):
    search = engine.search(_TAG)
    dispatch = engine.map(_latest_start).then(_priority)
    rankings = {}
    replies = []
    for document in payload:
        hits = search.apply((document,))[0]
        if not hits:
            replies.append(())
            continue
        width = min(_LIMIT, len(hits))
        if width not in rankings:
            rankings[width] = dispatch.top(width)
        # Exclude the station and text offsets from the calculation. Resolve
        # the winning positions against this revision, even on a replay.
        details = tuple(hit.values[1:5] for hit in hits)
        positions = rankings[width].apply(details)
        replies.append(tuple((*hits[i].spans[0], hits[i].values[5]) for i in positions))
    return tuple(replies)


def inputs(seed):
    rng = Random(seed)
    work = (
        ("LABEL", 1, 40, ("Replace worn range labels.", "Update shelf ends.",
                          "Add signs for the new display.")),
        ("HOLD", 1, 8, ("Stage books on the pickup rack.", "Sort holds into trays.",
                        "Move requested volumes to the desk.")),
        ("ROOM", 4, 36, ("Arrange chairs for a workshop.", "Set up the reading circle.",
                         "Prepare seats for the next booking.")),
    )
    notices = ("Use the main lift for carts.", "Return spare trays to the sorting area.",
               "Keep the west corridor clear.", "Use the east lift during deliveries.")

    def task(site):
        kind, low, high, notes = rng.choice(work)
        count = rng.randint(low, high)
        hour, minute = divmod(rng.randrange(9 * 12, 20 * 12) * 5, 60)
        floor, station = divmod(site, 14)
        return (f"- PREP[{kind} {count} by {hour:02d}:{minute:02d} "
                f"at F{floor + 1}-{station + 1:02d}] {rng.choice(notes)}\n")

    def board():
        sites = sorted(rng.sample(range(84), rng.randint(56, 78)))
        return {site: task(site) for site in sites}

    def render(rows, notice):
        return "Floor service plan\n" + notice + "\n\n" + "".join(rows.values())

    rows = board()
    notice = rng.choice(notices)
    local = []
    for revision in range(20):
        action = revision % 5
        if action in (1, 4):
            site = rng.choice(tuple(rows))
            rows[site] = task(site)
        elif action == 2:
            active = [site for site, row in rows.items() if "PREP[" in row]
            site = rng.choice(active)
            rows[site] = rows[site].replace("PREP[", "DONE[")
        elif action == 3:
            notice = rng.choice([text for text in notices if text != notice])
        local.append(render(rows, notice))

    turnover = tuple(render(board(), rng.choice(notices)) for _ in range(20))
    return {"local": tuple(local), "turnover": turnover}
