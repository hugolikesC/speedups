"""Match printed rail itinerary legs across several timetable formats."""


def label():
    return "Normalize rail itinerary labels for timetable matching"


def unique(seed, n):
    stations = (b"ALD", b"BAY", b"CED", b"DUN", b"ELM", b"FEN", b"GLN", b"HIL",
                b"IVY", b"JET", b"KIL", b"LOW", b"MAR", b"NOR", b"OAK", b"PIN",
                b"QUA", b"REE", b"SOU", b"TIN", b"UPP", b"VAL", b"WES", b"YEW",
                b"ARC", b"BRO", b"CLI", b"DOC", b"EAS", b"FOR", b"GRN", b"HAR")
    operators = (b"AR", b"EV", b"GL", b"WR")
    formats = (
        b"%s-%04d | %s -> %s | %02d:%02d -> %02d:%02d%s",
        b"%s %04d / %s>%s / %02d.%02d>%02d.%02d%s",
        b"%s%04d|%s => %s|%02d%02d => %02d%02d%s",
        b"%s.%04d / %s->%s / %02d:%02d > %02d:%02d%s",
    )
    rest, first = divmod(seed - 1, 8192)
    rest, origin = divmod(rest, 32)
    rest, span = divmod(rest, 16)
    operator, slot = divmod(rest, 64)

    rows = []
    for i in range(n):
        number = 1 + (first + i) % 8192
        carrier = operators[(operator + i // 8) % 4]
        start = (origin + i) % 32
        stops = 1 + (span + i // 32) % 16
        end = (start + stops) % 32
        departure = 360 + 15 * ((slot + 7 * i) % 64)
        days, arrival = divmod(departure + 20 + 15 * stops, 1440)
        pattern = formats[number % 4]
        row = pattern % (carrier, number, stations[start], stations[end],
                         departure // 60, departure % 60, arrival // 60, arrival % 60,
                         b"+1" if days else b"")
        rows.append(row.lower() if i % 3 == 1 else row)
    return tuple(rows)


def convert(item):
    text = item.upper()
    sections = text.replace(b"|", b"/")
    return sections.translate(None, b" .:-=")


def fast(items):
    n = len(items)
    if n < 8:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    sample = items if n <= 64 else items[:32] + items[-32:]
    grouped = 2 * len(set(sample)) <= len(sample)
    rows = dict.fromkeys(items) if grouped else items

    # NUL cannot occur in a printable record and survives the translation.
    table = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz|", b"ABCDEFGHIJKLMNOPQRSTUVWXYZ/")
    packed = b"\x00".join(rows).translate(table, b" .:-=")
    keys = packed.split(b"\x00")
    if grouped:
        lookup = dict(zip(rows, keys))
        return tuple(map(lookup.__getitem__, items))
    return tuple(keys)
