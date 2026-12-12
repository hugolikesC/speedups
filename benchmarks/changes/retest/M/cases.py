"""Invented guide pages and departure displays for an edit-stream comparison."""

from random import Random


def _index_page(request, read):
    """Encode a page's positional search postings, including shared notices."""
    body = read("body/" + request)
    if type(body) is not str:
        return None
    title = read("title/" + request)
    parts = [title] if type(title) is str else []
    for line in body.splitlines():
        if line.startswith("@"):
            line = read("notice/" + line[1:])
        if type(line) is str:
            parts.append(line)

    postings = {}
    position = 0
    for token in " ".join(parts).casefold().split():
        word = token.strip('.,!?"()')
        if word:
            postings.setdefault(word, []).append(str(position))
            position += 1
    return "\n".join(word + " " + " ".join(postings[word]) for word in sorted(postings))


def _guide(rng):
    places = ("Fern Grove", "Lantern Lake", "Pottery Lane", "Café Square",
              "Mill Island", "Orchard Hill", "East Meadow", "Swan Quay")
    notices = {
        "ferry": "The ferry takes bicycles after noon.",
        "steps": "The upper path has steep steps.",
        "market": "On market days, use the east gate.",
        "water": "Refill bottles at the stone fountain.",
    }
    pages = [f"walk-{i:02d}" for i in range(14)]
    state = {"notice/" + key: text for key, text in notices.items()}

    def draft(start, end, note):
        path = rng.choice(("wooden bridge", "canal path", "willow trail", "brick arch"))
        return (f"From {start}, follow the {path} to {end}.\n@{note}\n"
                f"Turn left at the sign for {start}.")

    routes = {}
    for i, page in enumerate(pages):
        start, end = routes[page] = rng.sample(places, 2)
        state["title/" + page] = start + " loop"
        state["body/" + page] = draft(start, end, tuple(notices)[i % len(notices)])

    # The search preview covers the same collection, including withdrawn IDs.
    frames = [({}, pages[:])]
    for edition in range(3):
        page, neighbour, withdrawn = rng.sample(pages, 3)
        notice = f"works-{edition}"
        shared = draft(*routes[page], notice)
        new = draft(*routes[neighbour], notice)
        for delta in (
            {"body/" + page: shared, "body/" + neighbour: new},
            {"notice/" + notice: "Follow the temporary signs past the quay."},
            {"title/" + page: routes[page][1] + " via " + routes[page][0]},
            {"body/" + withdrawn: None, "notice/market": None},
            {"body/" + page: draft(*routes[page], "water"),
             "notice/" + notice: "The riverside path has reopened."},
            {"body/" + withdrawn: draft(*routes[withdrawn], "steps"),
             "notice/market": notices["market"], "notice/" + notice: None},
        ):
            frames.append((delta, pages[:]))
    return "m-guide-index", _index_page, state, frames


def _departure(request, read):
    """Render a fixed-width board row with a conditional destination alias."""
    line = read("line/" + request)
    stop = read("stop/" + request)
    if type(line) is not str or type(stop) is not str:
        return None
    name = read("name/" + stop)
    if type(name) is not str:
        name = stop

    eta = read("eta/" + request)
    if type(eta) is int:
        now = read("minute")
        if type(now) is not int:
            return None
        left = eta - now
        status = "due" if left <= 0 else f"{left} min" if left < 100 else "99+ min"
    else:
        status = "cancel" if eta == "cancelled" else "--"

    width = read("columns")
    if type(width) is not int or not 16 <= width <= 80:
        width = 30
    room = width - 13
    if len(name) > room:
        short = read("short/" + stop)
        if type(short) is str:
            name = short
        if len(name) > room:
            name = name[:room - 1] + "~"
    return f"{line[:4]:<4} {name:<{room}} {status:>7}"


def _board(rng):
    destinations = (
        ("Glasshouse Gardens", "Glasshouse"), ("Bay", None),
        ("North Port Interchange", "North Port"), ("Timber Wharf", "Wharf"),
        ("Museum", None), ("Paper Mill Junction", "Mill Jct"),
        ("Maple Park", None), ("Harbour Market", "Market"),
    )
    minute = 8 * 60 + rng.randrange(30)
    state = {"minute": minute, "columns": 24}
    codes = []
    for i, (name, short) in enumerate(destinations):
        code = f"d{i}"
        codes.append(code)
        state["name/" + code] = name
        if short:
            state["short/" + code] = short

    # Two scheduled departures per minute. Preserve timetable order even
    # when a real-time prediction changes or temporarily disappears.
    trips = [f"trip-{i:03d}" for i in range(96)]
    for i, trip in enumerate(trips):
        state["line/" + trip] = rng.choice(("R4", "S12", "L7", "T18", "X2"))
        state["stop/" + trip] = rng.choice(codes)
        state["eta/" + trip] = minute + i // 2 + rng.randrange(4)

    frames = []
    for tick in range(48):
        top = 2 * (tick // 2)
        requests = trips[top:top + 48]
        delta = {}
        if tick and tick % 2 == 0:
            delta["minute"] = minute + tick // 2
        if tick and tick % 8 == 0:
            delta["columns"] = (36, 22, 29)[tick // 8 % 3]
        if tick % 2:
            # Half-minute feed. A cancellation and a missing prediction
            # each last one refresh before a corrected estimate arrives.
            for i in rng.sample(range(top, top + 48), 7):
                delta["eta/" + trips[i]] = minute + i // 2 + rng.randrange(7)
            delta["eta/" + requests[10]] = "cancelled"
            delta["eta/" + requests[17]] = None
        elif tick:
            for i in (top + 8, top + 15):
                delta["eta/" + trips[i]] = minute + i // 2 + rng.randrange(3)
        frames.append((delta, requests))
    return "m-departure-display", _departure, state, frames


def cases(seed):
    """Yield two fully materialized deterministic streams in stable order."""
    rng = Random(seed)
    yield _guide(rng)
    yield _board(rng)
