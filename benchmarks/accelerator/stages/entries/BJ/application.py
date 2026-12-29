"""Chronological labels for scheduled placements on a channel display."""

from datetime import date, timedelta


_DAYS = (b"Mon", b"Tue", b"Wed", b"Thu", b"Fri", b"Sat", b"Sun")


def label():
    return "Chronological display keys for broadcast placements"


def make(seed, n, k):
    if not n:
        return ()
    monday = date(2024, 1, 1) + timedelta(weeks=(seed - 1) % 520)
    dates = []
    for offset in range(7):
        day = monday + timedelta(days=offset)
        dates.append(f"{day.day:02d}{day.month:02d}{day.year:04d}")

    slots = []
    for residue in range(k):
        position = (97 * seed + 173 * residue) % (7 * 96 * 16)
        quarter, channel = divmod(position, 16)
        day_index, tick = divmod(quarter, 96)
        hour, minute = 6 + tick // 4, (tick % 4) * 15
        slots.append(f"{dates[day_index]}/{hour:02d}{minute:02d}/{channel + 1:02d}")

    first = (seed - 1) * 8192 + 1
    return tuple(f"P{first + i:013d} {slots[i % k]}" for i in range(n))


def prepare(item):
    """Extract the ASCII slot code after the fixed-width placement reference."""
    return item[15:].encode("ascii")


def _header(code):
    day = date(int(code[4:8]), int(code[2:4]), int(code[:2]))
    hour = int(code[9:11])
    if hour >= 24:
        day += timedelta(days=1)
        hour -= 24
    return b"%s %s %02d:" % (day.isoformat().encode("ascii"), _DAYS[day.weekday()], hour)


def finish(value):
    """Emit sortable display bytes in calendar time."""
    return _header(value) + value[11:13] + b"  Channel " + value[14:]


def fast(items):
    labels = {}
    headers = {}
    endings = {}
    output = []
    for item in items:
        slot = item[15:]
        result = labels.get(slot)
        if result is None:
            # The date rolls over at an hour boundary, independent of the minute.
            hour_key = slot[:11]
            prefix = headers.get(hour_key)
            if prefix is None:
                headers[hour_key] = prefix = _header(hour_key)
            minute_channel = slot[11:]
            suffix = endings.get(minute_channel)
            if suffix is None:
                suffix = minute_channel.replace("/", "  Channel ").encode("ascii")
                endings[minute_channel] = suffix
            labels[slot] = result = prefix + suffix
        output.append(result)
    return tuple(output)
