"""Expand court fixture tickets into lines for the venue board."""


def label():
    return "Fixture board with finish and next booking times"


def unique(seed, n):
    formats = ("2x20+05/08", "4x08+02/07", "2x30+10/12",
               "3x12+04/09", "4x10+03/10", "2x25+05/10")
    tickets = []
    for index in range(n):
        # Each division has 28 sides and four courts at its own venue.
        block, match = divmod(index, 14)
        week, venue = divmod(block, 24)
        division = (venue + seed) % 24
        wave, court = divmod(match, 4)
        draw = seed + seed // (division + 1)
        start = 480 + 15 * ((draw + 3 * week + division) % 17) + 90 * wave
        hour, minute = divmod(start, 60)
        rules = formats[(division + draw) % len(formats)]

        # Rotate 27 sides against a fixed 28th to produce one round.
        pivot = (draw + week) % 27
        a = (pivot + match) % 27
        b = 27 if match == 0 else (pivot - match) % 27
        if (match + week) % 2:
            a, b = b, a
        tickets.append(f"{hour:02}:{minute:02} {rules} R{week+1:02} "
                       f"D{division+1:02} C{court+1} {a+1:02} v {b+1:02}")
    return tuple(tickets)


def convert(item):
    """Read HH:MM NxPP+BB/RR followed by the fixture description."""
    start = int(item[:2]) * 60 + int(item[3:5])
    periods = int(item[6])
    play = int(item[8:10])
    pause = int(item[11:13])
    reset = int(item[14:16])
    end = start + periods * play + (periods - 1) * pause
    next_slot = ((end + reset + 14) // 15) * 15
    eh, em = divmod(end, 60)
    nh, nm = divmod(next_slot, 60)
    return f"{item[:5]}-{eh:02}:{em:02} next {nh:02}:{nm:02}{item[16:]}"


def fast(items):
    """Reuse a time heading across distinct fixtures with the same booking."""
    n = len(items)
    if not n:
        return ()
    if n == 1:
        return (convert(items[0]),)
    lines = dict.fromkeys(items)
    if len(lines) == 1:
        return (convert(items[0]),) * n
    headings = {}
    for item in lines:
        booking = item[:16]
        heading = headings.get(booking)
        if heading is None:
            line = convert(item)
            headings[booking] = line[:22]  # HH:MM-HH:MM next HH:MM
        else:
            line = heading + item[16:]
        lines[item] = line
    if len(lines) == n:
        return tuple(lines.values())
    return tuple(map(lines.__getitem__, items))
