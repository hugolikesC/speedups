"""Count bookable court sessions in a weekly park schedule."""


def label():
    return "Weekly reservation capacity of park courts"


def unique(seed, n):
    masks = ("MTWTFSS", "MTWTF--", "-----SS", "-TWTFSS", "MTWTFS-", "--WTFSS")
    lengths = (30, 45, 60, 90)

    def clock(quarters):
        return f"{quarters // 4:02d}:{15 * (quarters % 4):02d}"

    rows = []
    first = (seed - 1) * 8192 + 1
    for serial in range(first, first + n):
        # Step through combinations of opening days, slot size and four times.
        plan = serial * 7919
        plan, days = divmod(plan, len(masks))
        plan, slot = divmod(plan, len(lengths))
        plan, opening = divmod(plan, 13)
        plan, pause = divmod(plan, 7)
        plan, resume = divmod(plan, 5)
        closing = plan % 19
        rows.append(
            f"C{serial:06d} {masks[days]} {lengths[slot]} "
            f"{clock(26 + opening)}-{clock(44 + pause)} "
            f"{clock(52 + resume)}-{clock(66 + closing)}"
        )
    return tuple(rows)


def convert(item):
    _, days, minutes, morning, afternoon = item.split(" ")
    length = int(minutes)
    sessions = 0
    for window in (morning, afternoon):
        opening, closing = window.split("-")
        h1, m1 = opening.split(":")
        h2, m2 = closing.split(":")
        duration = 60 * (int(h2) - int(h1)) + int(m2) - int(m1)
        sessions += duration // length
    return (7 - days.count("-")) * sessions


def fast(items):
    if not items:
        return ()
    if items[0] == items[-1] and items.count(items[0]) == len(items):
        return (convert(items[0]),) * len(items)

    def minutes(window):
        # HH:MM-HH:MM. Subtract matching digits before applying place values.
        return (600 * (ord(window[6]) - ord(window[0]))
                + 60 * (ord(window[7]) - ord(window[1]))
                + 10 * (ord(window[9]) - ord(window[3]))
                + ord(window[10]) - ord(window[4]))

    rows = dict.fromkeys(items)
    durations = {}
    lookup = durations.get
    for row in rows:
        _, days, slot, morning, afternoon = row.split(" ")
        length = int(slot)
        am = lookup(morning)
        if am is None:
            durations[morning] = am = minutes(morning)
        pm = lookup(afternoon)
        if pm is None:
            durations[afternoon] = pm = minutes(afternoon)
        rows[row] = (7 - days.count("-")) * (am // length + pm // length)
    if len(rows) == len(items):
        return tuple(rows.values())
    return tuple(map(rows.__getitem__, items))
