"""Minute-by-minute capacity planning for a queue of thumbnail batches."""

from random import Random


def label():
    return ("Thumbnail imports with hourly upload bursts and quiet shifts",
            "Thumbnail imports after a processing outage with a large backlog")


def _add(schedule, rate, minutes):
    if schedule and schedule[-1][0] == rate:
        minutes += schedule.pop()[1]
    schedule.append((rate, minutes))


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    # A 24-hour forecast with ten office hours of intermittent uploads.
    initial = (pick(25), pick(4))
    daily = [(0, 300), (1 + pick(2), 120)]
    for _ in range(10):
        base = 2 + pick(3)
        offset = 10 + pick(16)
        burst = 4 + pick(9)
        _add(daily, base, offset)
        _add(daily, 5 + pick(3), burst)
        _add(daily, base, 60 - offset - burst)
    _add(daily, 1 + pick(2), 180)
    _add(daily, 0, 240)

    # On restart the workers are offline and several thousand batches await.
    restart = (3600 + pick(1501), 0)
    recovery = []
    for _ in range(8):
        _add(recovery, 2 + pick(5), 180)

    return {"ordinary": ("tank", initial, tuple(daily)),
            "adverse": ("tank", restart, tuple(recovery))}


def special(payload):
    """Advance to the next staffing decision under constant incoming load."""
    operation, (queued, workers), runs = payload
    if operation != "tank":
        raise ValueError(operation)
    log = bytearray()
    score = 0
    for incoming, remaining in runs:
        while remaining:
            if queued >= 20 and workers < 7:
                workers += 1
                log.append(workers)
                span = 1
            elif queued <= 8 and workers:
                workers -= 1
                log.append(workers)
                span = 1
            else:
                # No change now. Stop immediately before the next decision
                # whose starting queue permits an adjustment.
                span = remaining
                drift = incoming - workers
                if drift > 0 and workers < 7:
                    until = 1 + (19 - queued) // drift
                    if until < span:
                        span = until
                elif drift < 0 and workers:
                    until = 1 + (queued - 9) // (-drift)
                    if until < span:
                        span = until

            queued += span * (incoming - workers)
            if queued < 0:
                queued = 0
            score += span * workers * workers
            remaining -= span
    return (queued, workers), score, bytes(log)
