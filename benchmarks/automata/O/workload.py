"""Tab padding and final column modulo eight in an editable byte stream."""

import random
import re


_RESET = re.compile(rb"[\t\r\n]")
_BLOCK = 16_384


def _tables():
    transitions = tuple(
        tuple(0 if b in (9, 10, 13) else (s + 1) % 8 for b in range(256))
        for s in range(8)
    )
    costs = tuple(tuple(8 - s if b == 9 else 0 for b in range(256))
                  for s in range(8))
    return transitions, costs


def _last(buf, lo, hi):
    return max(buf.rfind(b"\t", lo, hi), buf.rfind(b"\r", lo, hi),
               buf.rfind(b"\n", lo, hi))


def _tail_start(buf, lo, hi):
    """First byte after the last reset in [lo, hi), or lo if none."""
    # Check a short tail first so an absent kind of reset needn't cause
    # a search back to the start of the document on every field edit.
    near = max(lo, hi - 128)
    last = _last(buf, near, hi)
    if last < 0 and near > lo:
        last = _last(buf, lo, near)
    return max(lo, last + 1)


def _spaces(part):
    tabs = part.count(b"\t")
    if not tabs:
        return 0
    return len(part.expandtabs(8)) - len(part) + tabs


def _score(buf, lo, hi, trailer=b""):
    """Count spaces emitted by tabs, using bounded expansion buffers."""
    total = 0
    while hi - lo > _BLOCK:
        cut = lo + _BLOCK
        # Back up by at most seven ordinary bytes to a zero residue.
        cut -= (cut - _tail_start(buf, lo, cut)) & 7
        total += _spaces(buf[lo:cut])
        lo = cut
    part = buf[lo:hi]
    if trailer:
        part += trailer
    return total + _spaces(part)


class _Tabs:
    __slots__ = ("_data", "_answer", "_tail")

    def __init__(self, initial):
        self._data = bytearray(initial)
        self._refresh()

    def _refresh(self):
        buf = self._data
        n = len(buf)
        self._tail = _tail_start(buf, 0, n)
        self._answer = (n - self._tail) & 7, _score(buf, 0, n)
        return self._answer

    def value(self):
        return self._answer

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self._answer
        buf = self._data
        end = start + len(data)
        delta = end - stop
        total = self._answer[1]
        tail = self._tail
        survives = stop < tail
        # The cached last reset can prove the removed range contains a
        # reset or lies entirely beyond the last one.
        removed_reset = start < tail and (
            not survives or _RESET.search(buf, start, stop) is not None
        )
        ordinary = not (removed_reset or _RESET.search(data))
        if not ordinary and 2 * (stop - start) > len(buf):
            # The new text is shorter than the two edit fragments together.
            buf[start:stop] = data
            return self._refresh()
        # Only the first surviving reset can have a different cost.
        # A zero score means there were no tabs at all before this edit.
        tab = None
        if survives and total and (not ordinary or delta % 8):
            event = _RESET.search(buf, stop, tail).start()
            if buf[event] == 9:
                tab = event

        if ordinary:
            if tab is not None:
                old = (tab - _tail_start(buf, 0, tab)) & 7
                total += old - ((old + delta) & 7)
            buf[start:stop] = data
        else:
            # Keep only the incoming residue's worth of ordinary bytes.
            base = tail if tail <= start else _tail_start(buf, 0, start)
            lo = start - ((start - base) & 7)
            trailer = b""
            if tab is not None:
                trailer = b" " * ((tab - stop) & 7) + b"\t"
            total -= _score(buf, lo, stop, trailer)
            buf[start:stop] = data
            total += _score(buf, lo, end, trailer)
            if not survives:
                after = _tail_start(data, 0, len(data))
                tail = start + after if after else base
        self._tail = tail + delta if survives else tail
        self._answer = (len(buf) - self._tail) & 7, total
        return self._answer


def special(initial, transitions, costs):
    """Use the exact eight-column convention implemented by _tables."""
    return _Tabs(initial)


def _clock(minutes):
    return b"%02d:%02d" % divmod(minutes, 60)


def cases(seed: int) -> dict:
    """Build a tab-separated departure board during an export revision."""
    rng = random.Random(seed)

    def pick(items):
        return items[int(rng.random() * len(items))]

    def trip(day, slot, extra=0):
        code = b"S" if extra else b"R"
        code += b"%02d-%02d" % (day + 1, extra or slot)
        when = _clock(300 + 10 * slot + extra)
        destination = pick((b"Central", b"West Quay", b"Hilltop", b"Old Mill",
                            b"Orchard Park", b"South Market", b"Airport"))
        bay = pick((b"1", b"2", b"3A", b"4", b"5", b"6B", b""))
        note = pick((b"express", b"local", b"all stops", b"", b"via ferry"))
        line = b"\t".join((code, when, destination, bay, note))
        return line + (b"\r\n" if day % 3 == 0 else b"\n")

    rows = [b"Run\tDepart\tDestination\tBay\tNotes\n"]
    rows.extend(trip(day, slot) for day in range(12) for slot in range(100))
    rows.append(b"Export\tDraft")
    visits = []
    for turn in range(12):
        # Alternate between two halves of the timetable. Some imported
        # rows have a run of spaces or a missing record terminator.
        day = turn // 2 + 6 * (turn % 2)
        slot = int(rng.random() * 94)
        i = 1 + 100 * day + slot
        rows[i + 1] = rows[i + 1].replace(b"\t", b"   ", 1)
        rows[i + 3] = rows[i + 3].rstrip(b"\r\n")
        visits.append((day, slot, i))

    initial = b"".join(rows)
    edits = []

    def change(index, start, stop, payload):
        offset = sum(map(len, rows[:index]))
        edits.append((offset + start, offset + stop, payload))
        row = rows[index]
        rows[index] = row[:start] + payload + row[stop:]

    change(0, 0, 3, b"Service")
    for day, slot, i in visits:
        # Retime a train and extend or reroute it.
        clock = rows[i].index(b"\t") + 1
        change(i, clock, clock + 5, _clock(300 + 10 * slot + pick((2, 5, 8))))
        dest = clock + 6
        change(i, dest, rows[i].index(b"\t", dest),
               pick((b"Westerly", b"North", b"Lakeside Terminal", b"River Road")))

        gap = rows[i + 1].index(b"   ")
        change(i + 1, gap, gap + 3, b"\t")
        row = rows[i + 2]
        a, b = row.rindex(b"\t") + 1, len(row.rstrip(b"\r\n"))
        change(i + 2, a, b, b"" if a < b else b"via bridge")
        end = len(rows[i + 3])
        change(i + 3, end, end, b"\r\n" if day % 3 == 0 else b"\n")

        # Replace a cancelled service with extra shuttle departures.
        change(i + 4, 0, len(rows[i + 4]), b"")
        extras = pick((1, 2, 4, 6, 9))
        bundle = b"".join(trip(day, slot + 4, j) for j in range(1, extras + 1))
        change(i + 5, 0, 0, bundle)

    last = len(rows) - 1
    for part in (b"\t", b"review", b"ed"):
        end = len(rows[last])
        change(last, end, end, part)
    change(last, len(rows[last]) - 8, len(rows[last]), b"ready")
    change(last, len(rows[last]), len(rows[last]), b"\n")
    transitions, costs = _tables()
    return {"timetable-tabs": (initial, transitions, costs, edits)}
