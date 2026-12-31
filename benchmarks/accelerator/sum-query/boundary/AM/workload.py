"""Crew time for alternative assignments at a venue assembly desk."""

SOURCE = "sum((shift[2] + shift[3]) * (packet[1] - shift[1] + packet[2] + packet[3]) for packet in packets for shift in shifts if shift[1] < packet[1])"


def direct(data):
    packets = data["packets"]
    shifts = data["shifts"]
    return sum((shift[2] + shift[3]) * (packet[1] - shift[1] + packet[2] + packet[3])
               for packet in packets for shift in shifts if shift[1] < packet[1])


def generate(seed, n):
    """Produce overlapping call times at a shared dispatch desk."""
    stream = seed & 4294967295

    def choose(options):
        nonlocal stream
        stream = (22695477 * stream + 1) & 4294967295
        return options[(stream * len(options)) >> 32]

    shifts = []
    packets = []
    for first in range(0, n, 4):
        # An advance crew, two main crews and a relief crew report in waves.
        opening = choose((-15, 0, 0, 0, 0, 15))
        advance = choose((30, 45, 60))
        reports = (opening - advance, opening, opening, opening + 30)
        releases = (opening, opening, opening + 15, opening + choose((15, 30, 60)))
        for position in range(min(4, n - first)):
            number = first + position + 1
            assemblers = choose((2, 3, 3, 4, 4, 5, 6, 8))
            leads = 2 if assemblers >= 6 else 1
            assembly = choose((15, 20, 25, 30, 30, 45, 60, 75))
            handover = choose((5, 5, 10, 15))
            shifts.append((number, reports[position], assemblers, leads))
            packets.append((number, releases[position], assembly, handover))
    return {"packets": tuple(packets), "shifts": tuple(shifts)}
