"""Turn compact timetable exports into display lines for a bus terminal."""

from itertools import repeat


def label():
    return "Format bus departures for uppercase platform displays"


def unique(seed, n):
    stems = (b"cedar", b"maple", b"reed", b"oak", b"elm", b"birch", b"ash", b"willow")
    stops = (b"park", b"quay", b"hill", b"market", b"depot", b"square", b"green", b"end")
    ways = (b"lane", b"road", b"bridge", b"gate", b"pier", b"arch", b"walk", b"cross")
    # Rotate route numbers, departure minutes, place names and bays independently.
    rest, first = divmod(seed - 1, 999)
    rest, phase = divmod(rest, 15)
    rest, stop = divmod(rest, 64)
    bay, way = divmod(rest, 64)
    rows = []
    for i in range(n):
        slot, line = divmod(i, 128)
        route = 1 + (first + line) % 999
        minute = (phase + first + 2 * (line // 18)) % 15
        h, m = divmod(360 + 15 * slot + minute, 60)
        end_type, end_name = divmod((stop + first + 9 * line) % 64, 8)
        via_type, via_name = divmod((way + first + 11 * line) % 64, 8)
        letter = 97 + (bay + first + line) % 18
        rows.append(b"%02d:%02d_r%03d_to_%s_%s_via_%s_%s_bay_%c" % (
            h, m, route, stems[end_name], stops[end_type],
            stems[via_name], ways[via_type], letter))
    return tuple(rows)


def convert(item):
    return item.replace(b"_", b" ").upper()


def fast(items):
    n = len(items)
    if n < 8:
        return tuple(map(convert, items))
    table = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz_", b"ABCDEFGHIJKLMNOPQRSTUVWXYZ ")
    if n >= 256:
        sample = items[::(n + 31) // 32]
        if 4 * len(set(sample)) <= 3 * len(sample):
            # Only exact equality over the full batch authorizes sharing.
            lines = dict.fromkeys(items)
            if len(lines) == 1:
                return (items[0].translate(table),) * n
            for item in lines:
                lines[item] = item.translate(table)
            return tuple(map(lines.__getitem__, items))
    return tuple(map(bytes.translate, items, repeat(table)))
