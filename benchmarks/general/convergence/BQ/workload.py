"""Reconcile a four-station packaging line display from buffered mode reports."""

from random import Random


def _transitions():
    rows = []
    for station in range(4):
        shift = 2 * station
        keep = 255 ^ (3 << shift)
        for mode in range(4):
            value = mode << shift
            rows.append(bytes((s & keep) | value for s in range(256)))
    return tuple(rows)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # Exercise both ends of the display encoding and sample the rest without
    # replacement. Randomly assign 16 logs to recent checkpoints.
    pool = list(range(2, 254))
    starts = [0, 1, 254, 255]
    for _ in range(60):
        starts.append(pool.pop(pick(len(pool))))

    histories = []
    recent = 16
    while starts:
        if pick(len(starts)) < recent:
            count = pick(96)
            recent -= 1
        else:
            count = 768 + pick(1536)
        initial = starts.pop(pick(len(starts)))
        modes = [(initial >> (2 * k)) & 3 for k in range(4)]
        sources = [0, 1, 2, 3]
        if pick(5) == 0:
            sources.pop(pick(4))

        reports = bytearray()
        while len(reports) < count:
            station = sources[pick(len(sources))]
            batch = 1 + pick(5)
            if pick(12) == 0:
                batch += 8 + pick(17)
            mode = modes[station]
            for _ in range(min(batch, count - len(reports))):
                # Periodic reports can repeat a mode or cross a changeover.
                if pick(10) == 0:
                    if mode == 0:
                        mode = 1
                    elif mode == 1:
                        mode = 3
                    elif mode == 2:
                        mode = 3 if pick(4) else 0
                    else:
                        mode = 2 if pick(4) else 0
                reports.append(4 * station + mode)
            modes[station] = mode
        histories.append((initial, bytes(reports)))
    return {"Packaging line equipment modes": (_transitions(), tuple(histories))}


def special(label, table, histories):
    """Apply just the latest report from each station, retaining silent modes."""
    owners = bytes(e // 4 for e in range(16)) + bytes(240)
    answers = []
    for state, events in histories:
        tags = events[-128:].translate(owners)
        offset = len(events) - len(tags)
        for station in range(4):
            pos = tags.rfind(station)
            if pos < 0 and offset:
                # Expand at most once. Earlier hits are still the latest reports.
                tags = events.translate(owners)
                offset = 0
                pos = tags.rfind(station)
            if pos >= 0:
                state = table[events[offset + pos]][state]
        answers.append(state)
    return tuple(answers)
