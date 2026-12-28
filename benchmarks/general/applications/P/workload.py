"""Facility-wide free-throw totals and consecutive makes across drills."""

from random import Random


# A make is byte 1. Misses and all record boundaries end a streak.
_KEEP_MAKES = b"\x00\x01" + b"\x00" * 254


def cases(seed):
    rng = Random(seed)
    weeks = []
    for _ in range(7):
        drills = []
        for _ in range(7):
            count = 20 + int(7 * rng.random())
            for _ in range(count):
                chance = (45 + int(46 * rng.random())) / 100
                drills.append(bytes(1 if rng.random() < chance else 0 for _ in range(50)))
        weeks.append(b"\xff".join(drills))
    snapshots = tuple(weeks[i] + b"\xff" + weeks[i + 1] for i in range(6))
    return {"Free throw totals and longest streak over two weeks": snapshots}


def scan(data):
    """Return makes, misses, separators, longest, opening and closing streaks."""
    made = data.count(1)
    missed = data.count(0)
    breaks = len(data) - made - missed
    runs = data.translate(_KEEP_MAKES).split(b"\x00")
    return made, missed, breaks, max(map(len, runs)), len(runs[0]), len(runs[-1])


def merge(a, b):
    ma, xa, sa, best_a, left_a, right_a = a
    mb, xb, sb, best_b, left_b, right_b = b
    longest = max(best_a, best_b, right_a + left_b)
    opening = left_a if xa or sa else ma + left_b
    closing = right_b if xb or sb else mb + right_a
    return ma + mb, xa + xb, sa + sb, longest, opening, closing


class _Scorebook:
    __slots__ = ()

    def apply(self, data):
        # Search for a record-breaking run directly, without listing all runs.
        n = len(data)
        made = data.count(1)
        if made == n:
            return n, 0, 0, n, n, n
        missed = data.count(0)
        breaks = n - made - missed
        if not made:
            return 0, missed, breaks, 0, 0, 0

        flags = data.translate(_KEEP_MAKES)
        opening = flags.find(0)
        last_stop = flags.rfind(0)
        closing = n - last_stop - 1
        best = max(opening, closing)
        pos = opening + 1
        while last_stop - pos > best:
            start = flags.find(b"\x01" * (best + 1), pos, last_stop)
            if start < 0:
                break
            # The first match starts a run. A stop exists at last_stop.
            end = flags.find(0, start + best + 1)
            best = end - start
            pos = end + 1
        return made, missed, breaks, best, opening, closing


def special():
    return _Scorebook()
