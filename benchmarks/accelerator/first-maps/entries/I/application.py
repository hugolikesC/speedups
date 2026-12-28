"""Compute the wait from arrival to a catchable weekly ferry service."""


def label():
    return "Ferry connections on a weekly timetable"


def unique(seed, n):
    rest, start = divmod(seed - 1, 10080)
    rest, sailing = divmod(rest, 288)
    pattern, transfer = divmod(rest, 20)
    rows = []
    for i in range(n):
        # A step coprime to the minutes in a week visits each arrival once.
        day, arrive = divmod((start + 997 * i) % 10080, 1440)
        leave = 5 * ((start + sailing + 47 * i) % 288)
        change = 5 * ((start + transfer + 7 * i) % 20)
        service = 1 + (start + pattern + 31 * i) % 127
        days = format(service, "07b").encode("ascii")
        rows.append(b"%d %02d:%02d %02d %02d:%02d %s" %
                    (day + 1, arrive // 60, arrive % 60, change,
                     leave // 60, leave % 60, days))
    return tuple(rows)


def convert(item):
    weekday, arrival, transfer, departure, days = item.split()
    arrive = 60 * int(arrival[:2]) + int(arrival[3:])
    leave = 60 * int(departure[:2]) + int(departure[3:])
    shift, ready = divmod(arrive + int(transfer), 1440)
    if ready > leave:
        shift += 1
    first = (int(weekday) - 1 + shift) % 7
    extra = (days + days).index(b"1", first) - first
    return (shift + extra) * 1440 + leave - arrive


def fast(items):
    if not items:
        return ()

    def wait(row):
        # Subtract matching decimal places. Their ASCII offsets cancel.
        gap = (600 * (row[11] - row[2]) + 60 * (row[12] - row[3])
               + 10 * (row[14] - row[5]) + row[15] - row[6])
        minimum = 10 * row[8] + row[9] - 11 * 48
        shift = (minimum - gap + 1439) // 1440
        # The service mask begins at byte 17. ASCII 49 is the digit 1.
        slot = 17 + (row[0] - 49 + shift) % 7
        if row[slot] != 49:
            active = row.find(49, slot + 1)
            if active < 0:
                active = row.index(49, 17) + 7
            shift += active - slot
        return shift * 1440 + gap

    n = len(items)
    if n == 1:
        return (wait(items[0]),)
    copies = items.count(items[0])
    if copies == n:
        return (wait(items[0]),) * n
    if copies == 1 and items.count(items[n // 2]) == 1:
        return tuple(map(wait, items))

    waits = dict.fromkeys(items)
    for row in waits:
        waits[row] = wait(row)
    return tuple(map(waits.__getitem__, items))
