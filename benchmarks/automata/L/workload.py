"""Live word count while editing a trail maintenance bulletin."""

from random import Random


_ALNUM = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
_LINK = b"'-"
_BATCH = 40
_GROUPS = 12
_SLACK = 64


def _tables():
    # 0 outside, 1 after an alphanumeric byte, 2 after a possible connector.
    starts = tuple(int(b in _ALNUM) for b in range(256))
    inside = tuple(2 if b in _LINK else starts[b] for b in range(256))
    silent = (0,) * 256
    return (starts, inside, starts), (starts, silent, silent)


def _tag(number):
    return b"Log %04d. " % number


def _report(number, choose):
    subject = choose((b"Our crew", b"The patrol", b"Two rangers", b"Local volunteers"))
    modal = choose((b"can", b"could", b"should"))
    action = choose((b"inspect", b"reopen", b"check", b"repair"))
    first, second = choose(((b"well", b"marked"), (b"flood", b"prone"),
                            (b"storm", b"damaged"), (b"tree", b"lined")))
    path = choose((b"trail", b"track", b"crossing", b"path"))
    site = choose((b"Willow Ridge", b"Pine Cove", b"Rock Creek", b"South Bluff"))
    note = choose((b"Water's still high.", b"A two-person team is on call.",
                   b"Today's crew left a first-aid kit.", b"Check the west gate at dusk."))
    lead = _tag(number) + subject + b" " + modal
    front = lead + b" " + action + b" the " + first
    line = front + b" " + second + b" " + path + b" at " + site + b". " + note + b"\n"
    return line, len(lead), len(front)


def cases(seed: int) -> dict[str, tuple]:
    draw = Random(seed).random

    def choose(options):
        return options[int(draw() * len(options))]

    size = _GROUPS * _BATCH
    reports = [_report(i, choose) for i in range(size)]
    initial = b"".join(line for line, _, _ in reports) + b"\nEditor's note: The south gate isn"
    draft = bytearray(initial)
    edits = []

    def edit(start, stop, payload):
        edits.append((start, stop, payload))
        draft[start:stop] = payload

    for keys in (b"'", b"t", b" ", b"open", b"."):
        edit(len(draft), len(draft), keys)

    serial = size
    for group in range(_GROUPS):
        number = group * _BATCH + choose(range(_BATCH))
        line, verb, space = reports[number]
        base = draft.index(line)
        # Hyphenate the compound adjective, sometimes correcting a double dash.
        at = base + space
        if group % 3 == 1:
            edit(at, at + 1, b"")
            edit(at, at, b"-")
        else:
            edit(at, at + 1, b"-")
            if group % 3 == 0:
                edit(at, at, b"-")
                edit(at, at + 1, b"")

        # A change of plan. Type can't, couldn't or shouldn't.
        at = base + verb
        if line[verb - 1] != ord("n"):
            edit(at, at, b"n")
            at += 1
        edit(at, at, b"'")
        if group in (1, 7):
            edit(at + 1, at + 1, b"y")
            edit(at + 1, at + 2, b"")
        edit(at + 1, at + 1, b"t")

        # Insert another district's notes about half a bulletin away.
        at = draft.index(_tag((number + size // 2) % size))
        count = choose(range(4, 19))
        paste = b"".join(_report(i, choose)[0] for i in range(serial, serial + count))
        edit(at, at, paste)
        serial += count

    transitions, costs = _tables()
    return {"trail-report-words": (initial, transitions, costs, edits)}


def _starts(buf, lo, hi):
    # The three possible endings of a word-start context cannot overlap themselves.
    return (buf.count(b" A", lo, hi) + buf.count(b" -A", lo, hi)
            + buf.count(b"--A", lo, hi))


def _end(buf, n):
    # The last two real classes end at n + 1, with leading spaces if needed.
    if buf[n + 1] == ord("A"):
        return 1
    return 2 if buf[n + 1] == ord("-") and buf[n] == ord("A") else 0


class _Editor:
    def __init__(self, initial, inside):
        # The row for state 1 already classifies each input byte.
        self.classes = bytes(b" A-"[i] for i in inside)
        buf = bytearray(b"  ")
        buf.extend(initial.translate(self.classes))
        buf.extend(b"  ")
        self._install(buf)

    def _install(self, buf):
        self.buf = buf
        self.gap, self.room = len(buf), 0
        self.result = _end(buf, len(buf) - 4), _starts(buf, 0, len(buf))
        return self.result

    def _keep(self, lo, hi):
        """Copy a retained range in padded coordinates, omitting the gap."""
        buf, gap, room = self.buf, self.gap, self.room
        if hi <= gap:
            return buf[lo:hi]
        if lo >= gap:
            return buf[lo + room:hi + room]
        return buf[lo:gap] + buf[gap + room:hi + room]

    def value(self):
        return self.result

    def replace(self, start, stop, data):
        if start == stop and not data:
            return self.result
        buf, gap, room = self.buf, self.gap, self.room
        n = len(buf) - room - 4
        if 2 * (stop - start) >= n:
            # Rebuild from survivors when at least half the document is cut.
            fresh = self._keep(0, start + 2)
            fresh.extend(data.translate(self.classes))
            fresh.extend(self._keep(stop + 2, n + 4))
            return self._install(fresh)

        delta = len(data) - (stop - start)
        hi = stop + 4
        offset = 0
        # A remote paste or overwrite in a contiguous window can leave the
        # gap near the typing position. Only its logical offset may change.
        direct = (delta == 0 or abs(delta) > _SLACK) and (gap <= start or hi <= gap)
        if direct:
            if gap <= start:
                offset = room
            else:
                self.gap += delta
        elif room:
            # Put the gap after both bytes of right context. Adjacent typing
            # and backspaces then already have it in the right place.
            if gap < hi:
                buf[gap:hi] = buf[gap + room:hi + room]
            elif gap > hi:
                buf[hi + room:gap + room] = buf[hi:gap]

        lo, hi = start + offset, hi + offset
        removed = _starts(buf, lo, hi)
        encoded = data.translate(self.classes)
        if direct:
            buf[lo + 2:hi - 2] = encoded
        else:
            replacement = encoded + buf[hi - 2:hi]
            free = room - delta
            if 0 <= free <= 2 * _SLACK:
                buf[lo + 2:hi + delta] = replacement
            else:
                free = _SLACK
                buf[lo + 2:hi + room] = replacement + bytes(free)
            self.gap, self.room = hi + delta, free

        state, words = self.result
        if n - stop < 2:
            state = _end(buf, n + delta + offset)
        self.result = state, words - removed + _starts(buf, lo, hi + delta)
        return self.result


def special(initial, transitions, costs):
    return _Editor(initial, transitions[1])
