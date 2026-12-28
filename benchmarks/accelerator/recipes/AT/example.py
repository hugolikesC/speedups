"""Assign the garden's next sign printing run from revised section sheets."""

import re
from operator import itemgetter
from random import Random


_REQUEST = r"^PRINT ([1-9][0-9]*)mm near=([0-9]+) far=([0-9]+) \| ([A-Z]+(?: [A-Z]+)*)$"
_SECTIONS = ("GATE", "HILL WALK", "TERRACE", "POND", "COURTYARD")
_COLLECTIONS = ("SPRING", "SUMMER", "AUTUMN", "WINTER", "WHITE", "GOLDEN",
                "SCENTED", "SHADE GARDEN", "ROCK GARDEN", "WOODLAND")
_DISPLAYS = ("IRISES", "WATER LILIES", "ROSES", "TREE FERNS", "TULIPS", "CAMELLIAS",
             "ORNAMENTAL GRASS", "WILDFLOWERS", "AZALEAS", "BLUEBELLS", "SNAPDRAGONS")


def label():
    return "Public garden exhibit signs by daily audience"


def _entry(rng, action):
    width = rng.choice((192, 216, 240, 300, 360, 420))
    near = 10 * rng.randint(4, 30)
    far = 10 * rng.randint(2, 24)
    title = rng.choice(_COLLECTIONS) + " " + rng.choice(_DISPLAYS)
    return f"{action} {width}mm near={near} far={far} | {title}"


def _section(rng):
    rows = [_entry(rng, "PRINT") for _ in range(rng.randint(12, 18))]
    rows.extend(_entry(rng, "HOLD") for _ in range(rng.randint(2, 5)))
    rng.shuffle(rows)
    return rows


def _revisions(rng, turnover):
    frames = []
    for step in range(16):
        if not step or turnover:
            sheets = [_section(rng) for _ in _SECTIONS]
        else:
            sheet = rng.choice(sheets)
            sheet[rng.randrange(len(sheet))] = _entry(rng, rng.choice(("PRINT", "PRINT", "HOLD")))
        frames.append(tuple(f"# {name}\n" + "\n".join(rows) + "\n"
                            for name, rows in zip(_SECTIONS, sheets)))
    return (6, tuple(frames))


def inputs(seed):
    rng = Random(seed)
    return {"local": _revisions(rng, False), "turnover": _revisions(rng, True)}


def _fit(request):
    width, near, far, title = request
    cols = int(width) // 20
    # A break at space i leaves i cells before it and len(title)-1-i after.
    large = len(title) <= cols or title.find(" ", len(title) - 1 - cols, cols + 1) >= 0
    return (20 if large else 12, near, far)


def _reach(plan):
    pitch, near, far = plan
    return int(near) + (int(far) if pitch == 20 else 0)


def _ticket(section, span, request, pitch, reach):
    width, _, _, title = request
    cols = int(width) // pitch
    if len(title) <= cols:
        lines = (title,)
    else:
        split = title.rfind(" ", 0, cols + 1)
        lines = (title[:split], title[split + 1:])
    return (section, span, pitch, lines, reach)


def direct(payload):
    limit, frames = payload
    pattern = re.compile(_REQUEST, re.MULTILINE)
    by_reach = itemgetter(0)
    replies = []
    for sheets in frames:
        candidates = []
        for section, sheet in enumerate(sheets):
            for match in pattern.finditer(sheet):
                request = match.groups()
                plan = _fit(request)
                candidates.append((_reach(plan), section, match, request, plan[0]))
        candidates.sort(key=by_reach, reverse=True)
        replies.append(tuple(_ticket(section, match.span(), request, pitch, reach)
                             for reach, section, match, request, pitch in candidates[:limit]))
    return tuple(replies)


def integrated(engine, payload):
    limit, frames = payload
    search = engine.search(_REQUEST, re.MULTILINE)
    leaders = engine.map(_fit).then(_reach).top(limit)
    replies = []
    for sheets in frames:
        hits = [(section, hit) for section, row in enumerate(search.apply(sheets))
                for hit in row]
        requests = tuple(hit.values[1:] for _, hit in hits)
        tickets = []
        for pos in leaders.apply(requests):
            section, hit = hits[pos]
            plan = _fit(requests[pos])
            tickets.append(_ticket(section, hit.spans[0], requests[pos], plan[0], _reach(plan)))
        replies.append(tuple(tickets))
    return tuple(replies)
