"""Locate the first received weather report for a station and UTC interval start."""

from random import Random


def project(row):
    station, day, minute, offset, duration, ending, _, _, _ = row
    start = day * 1440 + minute - offset - duration * ending
    return start * 1000 + station


def special(rows, requests):
    """Resolve each requested key at most once while scanning in arrival order."""
    missing = set(requests)
    if not missing:
        return ()
    first = {}
    for i, (station, day, minute, offset, duration, ending, _, _, _) in enumerate(rows):
        key = (day * 1440 + minute - offset - duration * ending) * 1000 + station
        if key in missing:
            first[key] = i
            missing.remove(key)
            if not missing:
                break
    return tuple(first.get(key, -1) for key in requests)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Six hours starting at 13:00 UTC cross midnight on local device clocks.
    start = (1 + pick(360)) * 1440 + 13 * 60
    first_station = 100 + pick(780)
    phase = pick(4)
    zone = pick(3)
    reports = []
    for i in range(20):
        station = first_station + i
        offset = (0, 570, 600)[(zone + i // 4) % 3]
        duration = (5, 10, 15, 30)[(i + phase) % 4]
        ending = pick(2)
        temperature = 130 + pick(130)
        humidity = 40 + pick(50)
        for elapsed in range(0, 360, duration):
            if i == 0 and elapsed == 0:
                continue  # The first device missed its initial sample during startup.
            local = start + elapsed + offset + duration * ending
            day, minute = divmod(local, 1440)
            rain = pick(9) if pick(12) == 0 else 0
            row = (station, day, minute, offset, duration, ending,
                   temperature + pick(11) - 5, humidity + pick(7) - 3, rain)
            reports.append((i, elapsed, (elapsed + duration) * 60, row))

    # The reconciliation schedule is independent of received packet contents.
    requests = tuple((start + elapsed) * 1000 + first_station + i
                     for elapsed in (0, 300) for i in range(20))

    def arrivals(outage):
        packets = []
        for device, elapsed, sent, row in reports:
            if outage and device >= 15:
                continue  # A remote relay is still disconnected at export.
            if outage and sent <= 4 * 3600:
                arrival = 4 * 3600 + pick(900)
            else:
                arrival = sent + pick(90)
            packets.append((arrival, row))
            if (device == 1 and elapsed == 0) or pick(3 if outage else 40) == 0:
                packets.append((arrival + 30 + pick(120), row))
        packets.sort(key=lambda packet: packet[0])
        return tuple(row for _, row in packets)

    return {
        "ordinary": (arrivals(False), requests),
        "adverse": (arrivals(True), requests),
    }
