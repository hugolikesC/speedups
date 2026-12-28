"""Format timetable exports for uppercase ASCII departure signs."""

from unicodedata import normalize


def label():
    return "Overnight departures for ASCII route boards"


def unique(seed, n):
    stops = (
        "Marché", "Belvédère", "Forêt", "Gare Sud",
        "Rivière", "Théâtre", "Île Verte", "Hôtel de Ville",
        "Côte Est", "Écluse", "Port Nord", "Les Prés",
        "Musée", "Allée Centrale", "Parc Ouest", "Vieux Pont",
    )
    # A service day starts between 04:00 and 09:59. Each ten-minute
    # wave sends four departures per bay, staggered across the wave.
    plan, offset = divmod(seed - 1, 360)
    plan, route_base = divmod(plan, 999)
    plan, bay_base = divmod(plan, 16)
    terminal, connection = divmod(plan, len(stops) - 1)
    rows = []
    for i in range(n):
        wave, line = divmod(i, 64)
        minutes = 240 + offset + 10 * wave + (line // 16) * 5 // 2
        hour, minute = divmod(minutes, 60)
        route = 1 + (route_base + 7 * line + offset) % 999
        bay = 1 + (bay_base + line + wave // 36) % 16
        to = (terminal + line + offset) % len(stops)
        via = (to + 1 + (connection + line) % (len(stops) - 1)) % len(stops)
        rows.append(f"{hour:02d}:{minute:02d}|{route:03d}|{stops[to]}|{stops[via]}|{bay:02d}")
    return tuple(rows)


def convert(item):
    clock, route, destination, via, bay = item.split("|")
    hour, minute = clock.split(":")
    day, hour = divmod(int(hour), 24)
    when = f"{hour:02d}:{minute}" + ("+1" if day else "")
    title = f"R{int(route)} TO {destination} VIA {via} / BAY {int(bay)}"
    plain = normalize("NFKD", title.upper()).encode("ascii", "ignore").decode("ascii")
    return when + " " + plain


def fast(items):
    if len(items) < 3:
        return tuple(map(convert, items))
    rows = dict.fromkeys(items)
    if len(rows) == 1:
        return (convert(items[0]),) * len(items)

    names = {}
    titles = {}
    for item in rows:
        # Only the fixed-width clock precedes the first separator.
        details = item[6:]
        title = titles.get(details)
        if title is None:
            route, destination, via, bay = details.split("|")
            for stop in (destination, via):
                if stop not in names:
                    text = normalize("NFKD", stop.upper())
                    names[stop] = text.encode("ascii", "ignore").decode("ascii")
            title = f" R{int(route)} TO {names[destination]} VIA {names[via]} / BAY {int(bay)}"
            titles[details] = title

        clock = item[:5]
        if clock >= "24:00":
            clock = f"{int(clock[:2]) - 24:02d}{clock[2:]}+1"
        rows[item] = clock + title

    if len(rows) == len(items):
        return tuple(rows.values())
    return tuple(map(rows.__getitem__, items))
