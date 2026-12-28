"""Current holds from a rental desk's chronological reservation journal."""

from random import Random


_ASSETS = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_HOLD = 43     # +
_RELEASE = 45  # -


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    held = [False] * len(_ASSETS)
    journal = []
    snapshots = []
    for day in range(1, 39):
        today = []
        minutes = sorted(480 + draw(600) for _ in range(14 + draw(10)))
        for minute in minutes:
            # Three popular kits share 40 percent of desk activity.
            i = draw(3) if draw(10) < 4 else 3 + draw(23)
            action = _RELEASE if held[i] else _HOLD
            held[i] = not held[i]
            hour, minute = divmod(minute, 60)
            today.append(b"%02d %02d%02d %c%c\n" %
                         (day, hour, minute, action, _ASSETS[i]))
        if day >= 15:
            # Sometimes one terminal posts an entry a day late. The next
            # export includes it in its original chronological position.
            visible = today
            if draw(4) == 0:
                j = draw(len(today))
                visible = today[:j] + today[j + 1:]
            snapshots.append(b"".join(journal + visible))
        journal.extend(today)
    return {"Active equipment reservations at a rental desk": tuple(snapshots)}


def _update(data, start, held, seen):
    # Only item letters at or beyond start are new. Inspect the preceding
    # sign even if it was the final byte of an earlier snapshot.
    find = data.rfind
    for i, letter in enumerate(_ASSETS):
        j = find(letter, start)
        while j >= start:
            op = data[j - 1]
            if op == _HOLD or op == _RELEASE:
                bit = 1 << i
                seen |= bit
                if op == _HOLD:
                    held |= bit
                else:
                    held &= ~bit
                break
            j = find(letter, start, j)
    return held, seen, data[:1], data[-1:]


def scan(data):
    """Return held and mentioned masks, then the first and last bytes."""
    return _update(data, 1, 0, 0)


def merge(a, b):
    """Apply left actions, one possible split action, then right actions."""
    held, seen, first, tail = a
    newer, changed, head, last = b
    if not first:
        return b
    if not head:
        return a
    if tail in (b"+", b"-") and b"A" <= head <= b"Z":
        bit = 1 << (head[0] - 65)
        seen |= bit
        if tail == b"+":
            held |= bit
        else:
            held &= ~bit
    return (held & ~changed) | newer, seen | changed, first, last


class _Desk:
    __slots__ = ("previous", "reply")

    def __init__(self):
        self.previous = b""
        self.reply = (0, 0, b"", b"")

    def apply(self, data):
        old = self.previous
        if data.startswith(old):
            if len(data) == len(old):
                return self.reply
            result = _update(data, max(1, len(old)), self.reply[0], self.reply[1])
        else:
            result = scan(data)
        self.previous, self.reply = data, result
        return result


def special():
    return _Desk()
