"""Search a snapshot of room calendars for one room covering an entire proposal."""

from random import Random


def label():
    return ("Explore nearby times for a single meeting",
            "Move two workshop sessions that must use the same room")


def _span(start, length):
    return ((1 << length) - 1) << start


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def calendar():
        free = (1 << 160) - 1
        for day in range(5):
            # Existing bookings alternate with gaps in each eight-hour day.
            slot = pick(11)
            while slot < 32:
                length = min(2 + pick(6), 32 - slot)
                free &= ~_span(32 * day + slot, length)
                slot += length + pick(12)
        return free

    rooms = tuple(calendar() for _ in range(32))

    def proposals(paired):
        durations = (4, 6, 8) if paired else (2, 3, 4, 6, 8)
        forms = []
        for _ in range(36):
            length = durations[pick(len(durations))]
            day = pick(5)
            first = 32 * day + pick(33 - length)
            if paired:
                other = (day + 1 + pick(4)) % 5
                choices = [first, 32 * other + pick(33 - length)]
            else:
                choices = [first]
            forms.append((length, choices))

        events = []
        for _ in range(288):
            source = pick(len(forms))
            length, choices = forms[source]
            need = _span(choices[0], length)
            if paired:
                need |= _span(choices[1], length)
            events.append((source, need))

            # Update only this form's next proposal, without consulting rooms.
            if paired:
                j = pick(2)
                choices[j] = (choices[j] // 32) * 32 + pick(33 - length)
            else:
                day, slot = divmod(choices[0], 32)
                if pick(4) == 0:
                    day = (day + 1 + pick(4)) % 5
                else:
                    delta = (-2, -1, 1, 2)[pick(4)]
                    if not 0 <= slot + delta <= 32 - length:
                        delta = -delta
                    slot += delta
                choices[0] = day * 32 + slot
        return "stations", rooms, tuple(events)

    return {"ordinary": proposals(False), "adverse": proposals(True)}


def special(payload):
    """Intersect feasible room sets for each consecutive run in a request."""
    kind, rooms, events = payload
    if kind != "stations":
        raise ValueError(kind)
    # One 256-bit field per room. Only the low bit of each field is queried.
    packed = int.from_bytes(b"".join(r.to_bytes(32, "little") for r in rooms), "little")
    heads = int.from_bytes((b"\x01" + b"\x00" * 31) * len(rooms), "little")
    starts = [packed]
    answers = []
    for _, need in events:
        possible = heads
        while need and possible:
            first = need & -need
            rest = need & (need + first)  # clear the lowest consecutive run
            width = (need ^ rest).bit_count()
            while len(starts) < width:
                prev = starts[-1]
                starts.append(prev & (prev >> 1))
            possible &= starts[width - 1] >> (first.bit_length() - 1)
            need = rest
        answers.append(bool(possible))
    return tuple(answers)
