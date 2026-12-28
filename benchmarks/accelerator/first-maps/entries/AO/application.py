"""Turn a UTC sports feed into venue-local fixture board lines."""

from datetime import datetime, timedelta


_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
# Each venue group supplies an offset and a UTC start minute.
_SLOTS = ((-480, 60), (-300, 60), (0, 720), (60, 720),
          (330, 540), (570, 180), (600, 360), (720, 1380))


def label():
    return "Venue-local sports fixture boards"


def unique(seed, n):
    first = datetime(2024, 1, 6) + timedelta(weeks=seed % 521)
    feed = []
    for i in range(n):
        week, game = divmod(i, 128 * 8)
        league, court = divmod(game, 8)
        league = (league + seed) % 128
        offset, minute = _SLOTS[league % len(_SLOTS)]
        start = first + timedelta(weeks=week, minutes=minute)

        # Rotate fifteen teams around a fixed sixteenth team.
        pivot = (week + seed // 521) % 15
        home = 16 if court == 0 else 1 + (pivot - court) % 15
        away = 1 + (pivot + court) % 15
        if (court + week) % 2:
            home, away = away, home
        feed.append(
            f"{start.isoformat(timespec='minutes')}Z|{offset:+04d}|L{league + 1:03d}"
            f"|T{home:02d}|T{away:02d}|C{court + 1:02d}"
        )
    return tuple(feed)


def convert(item):
    stamp, offset, league, home, away, court = item.split("|")
    local = datetime.fromisoformat(stamp[:-1]) + timedelta(minutes=int(offset))
    when = local.isoformat(" ", timespec="minutes")
    return f"{_DAYS[local.weekday()]} {when} | {league} {court} | {home} v {away}"


def fast(items):
    if not items:
        return ()
    if items[0] == items[-1] and items.count(items[0]) == len(items):
        return (convert(items[0]),) * len(items)

    lines = dict.fromkeys(items)
    headings = {}
    for item in lines:
        # Both the UTC minute and the venue offset determine the local date.
        slot = item[:22]
        heading = headings.get(slot)
        if heading is None:
            local = datetime.fromisoformat(slot[:16]) + timedelta(minutes=int(slot[18:]))
            when = local.isoformat(" ", timespec="minutes")
            heading = headings[slot] = f"{_DAYS[local.weekday()]} {when}"
        lines[item] = f"{heading} | {item[23:27]} {item[36:]} | {item[28:31]} v {item[32:35]}"
    if len(lines) == len(items):
        return tuple(lines.values())
    return tuple(map(lines.__getitem__, items))
