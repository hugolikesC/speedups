"""Find the first receipt of a room booking across device clock formats."""

from random import Random


def project(row):
    room, day, hour, minute, clock, offset, duration, source = row
    if clock:
        hour = hour % 12 + (clock - 1) * 12
    utc = day * 1440 + hour * 60 + minute - offset
    return utc * 1000 + room


def special(rows, requests):
    """Retire a room as soon as its last distinct requested start is found."""
    pending = {}
    for key in requests:
        pending.setdefault(key % 1000, set()).add(key)

    first = {}
    for i, row in enumerate(rows):
        room = row[0]
        wanted = pending.get(room)
        if wanted is None:
            continue
        key = project(row)
        if key in wanted:
            first[key] = i
            wanted.remove(key)
            if not wanted:
                del pending[room]
                if not pending:
                    break
    return tuple(first.get(key, -1) for key in requests)


def _sample(rng, backfill):
    def pick(n):
        return int(rng.random() * n)

    # Fixed offsets for this synthetic period. Each panel keeps its own clock.
    devices = []
    for site, offset in enumerate((-420, 330, 600), 1):
        for number in range(1, 7):
            devices.append((100 * site + number, offset, pick(2)))
    for i in range(len(devices) - 1, 0, -1):
        j = pick(i + 1)
        devices[i], devices[j] = devices[j], devices[i]

    days = (0, 1, 2, 3, 4)
    if backfill:
        days += (7, 8, 9, 10, 11)
    audit_day = days[-1] if backfill else days[pick(len(days))]
    office = 1 + pick(3)
    if backfill:
        delayed_room, delayed_slot = devices[pick(len(devices))][0], 0
    else:
        delayed_room, delayed_slot = 100 * office + 1 + pick(6), 2

    agenda = []
    uploads = []
    summaries = []
    current = []
    for room, offset, half_day in devices:
        for day in days:
            for slot in range(7):
                if slot % 2 and pick(4) == 0:
                    continue
                local = 480 + 90 * slot + 15 * pick(3)
                duration = 30 + 15 * pick(3)
                utc = day * 1440 + local - offset

                # The audit list comes from the planned calendar, before
                # delivery. One scheduled report has yet to arrive.
                selected = slot == 0 if backfill else room // 100 == office
                if day == audit_day and selected:
                    agenda.append(utc * 1000 + room)
                    if room == delayed_room and slot == delayed_slot:
                        continue

                hour, minute = divmod(local, 60)
                clock = 0
                if half_day:
                    clock = 1 if hour < 12 else 2
                    hour = hour % 12 or 12
                uploads.append((room, day, hour, minute, clock, offset, duration, 0))

                # The building controller also reports each day's opening
                # booking in UTC. A live snapshot can precede queued history.
                if slot == 0:
                    ud, within = divmod(utc, 1440)
                    uh, um = divmod(within, 60)
                    row = (room, ud, uh, um, 0, 0, duration, 1)
                    if backfill and day == audit_day:
                        current.append(row)
                    else:
                        summaries.append(row)

    return tuple(current + uploads + summaries), tuple(sorted(agenda))


def cases(seed):
    rng = Random(seed)
    return {'ordinary': _sample(rng, False), 'adverse': _sample(rng, True)}
