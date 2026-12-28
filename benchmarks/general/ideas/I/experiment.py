"""Short-circuit pure checks with one remembered distance and one loss limit."""


def direct(fields, valid, start=0):
    """Scan once from the caller's starting field, wrapping if necessary."""
    if start == 0:
        for field in fields:
            if not valid(field):
                return False
    else:
        for i in range(start, len(fields)):
            if not valid(fields[i]):
                return False
        for i in range(start):
            if not valid(fields[i]):
                return False
    return True


def _reject(fields, valid, start, count):
    """First rejecting index on a circular arc, or -1. No rotated copy."""
    n = len(fields)
    end = start + count
    for i in range(start, min(end, n)):
        if not valid(fields[i]):
            return i
    for i in range(end - n):
        if not valid(fields[i]):
            return i
    return -1


class Probe:
    """Reuse only the rank of a rejection. Recheck the value on every call."""

    __slots__ = ("rank", "limit_size")

    def __init__(self, limit_size=False):
        self.rank = 0
        self.limit_size = limit_size

    def __call__(self, fields, valid, start=0):
        rank = self.rank
        if rank < 0:
            return direct(fields, valid, start)

        n = len(fields)
        if 0 < rank < n:
            i = (start + rank) % n
            candidate = fields[i]
            if self.limit_size and len(candidate) > len(fields[start]):
                self.rank = -2  # Decline an expensive jump for this script.
                return direct(fields, valid, start)
            if not valid(candidate):
                return False
            if _reject(fields, valid, start, rank) >= 0:
                self.rank = -1  # Paid one extra check. Stop speculating.
                return False
            failed = _reject(fields, valid, (i + 1) % n, n - rank - 1)
        else:
            failed = _reject(fields, valid, start, n)
        self.rank = (failed - start) % n if failed >= 0 else 0
        return failed < 0


# The examples below build independent, complete inputs. The starting field
# comes from the edit or placement request and is also given to the controls.
def programs():
    """Preview tab-separated conference programs in a 54-column terminal."""
    for v, start in enumerate((31, 9, 53, 22, 18)):
        rows = [f"{8 + i // 8:02d}:00\tRoom {i % 8}\tSession {100 * v + i}" for i in range(80)]
        block = [f"{9 + i // 2:02d}:{30 * (i % 2):02d}\tHall {v}\tWorkshop {i + 1}"
                 for i in range(16)]
        if v < 4:
            block += [f"17:00\tHall {v}\tVolunteer briefing and equipment collection",
                      f"17:15\tHall {v}\tPanel discussion with the workshop convenors"]
        else:
            block += ["17:00\tHall 4\tVolunteer briefing", "17:15\tHall 4\tPanel"]
        rows[start:start + len(block)] = block
        yield start, tuple(rows)


def shifts():
    """Check coverage of an event ramping up over sixteen days."""
    for proposal, start in enumerate((27, 8, 35, 14, 2)):
        days = []
        for day in range(56):
            staff = [0] * 24
            for hour in range(6, 22):
                staff[hour] = 1 + ((day * 13 + proposal * 5 + hour * (day + 3)) % 17) % 3
            staff[12] = 3
            if start <= day < start + 16:
                extra = 1 + (day - start) // 4
                if proposal >= 3:  # An outside crew takes the peak load.
                    extra = min(extra, 3)
                for hour in range(8, 20):
                    staff[hour] += extra
            if proposal == 3 and day == start:
                staff[12] += 4  # Opening-day overlap with another event.
            days.append(tuple(staff))
        yield start, tuple(days)


def masks():
    """Inspect separately stored alpha rows for a hole in a placed graphic."""
    for v, (top, center) in enumerate(((44, 28), (8, 26), (54, 27), (19, 28), (26, 28))):
        rows = []
        for y in range(96):
            gap = max(0, 24 - 2 * abs(y - top - center)) if v != 4 else 0
            ink = bytes((220 + (y + v) % 36,))
            rows.append(ink * 64 + bytes(gap) + ink * (256 - gap))
        yield top, tuple(rows)


def examples():
    def fits(line):
        return len(line.expandtabs(8)) <= 54

    def coverage(row):
        return row.count(b"\0") <= 10

    yield "program", fits, tuple(programs())
    yield "staff", lambda hours: max(hours) <= 6, tuple(shifts())
    yield "mask", coverage, tuple(masks())

    # The same predicate can have radically unequal costs across fields.
    short = (0, (b"\xff" * 16, bytes(16)))
    wide = tuple((0, (bytes(15) + bytes([j]), bytes(8191) + bytes([j]))) for j in range(1, 4))
    yield "wide-row", coverage, (short,) + wide
    # A one-off overlong workshop title before the regular closing notices.
    interrupted = list(programs())[:4]
    start, rows = interrupted[1]
    rows = list(rows)
    rows[start + 3] = "Workshop 4: Preparing and printing illustrated conference programs"
    rows[start + 16] = "17:00    Volunteer briefing"
    interrupted[1] = start, tuple(rows)
    yield "one-off", fits, tuple(interrupted)
    for name, starts, failures in (
        ("abrupt", (0, 0, 0, 0), (1, 0, 0, 0)),
        ("falling", (0, 0, 0, 0), (3, 2, 1, 0)),
        ("drift", (5, 21, 2, 12), (13, 30, 12, 23)),
        ("fixed", (5, 21, 2, 12), (0, 0, 0, 0)),
        ("pass", (5, 21, 2, 12), (-1, -1, -1, -1)),
    ):
        rows = tuple((h, tuple(b"N" if i == f else b"Y" for i in range(32)))
                     for h, f in zip(starts, failures))
        yield name, lambda flag: flag == b"Y", rows


def _prefer(fields, valid, start, preferred):
    """Control that always tries one field first, then resumes the given order."""
    if preferred is not None and not valid(fields[preferred]):
        return preferred
    for i in range(start, len(fields)):
        if i != preferred and not valid(fields[i]):
            return i
    for i in range(start):
        if i != preferred and not valid(fields[i]):
            return i
    return -1


def measure(mode, valid, requests):
    """A fresh script per measurement. The counters are outside the method."""
    calls = units = jumps = hits = losses = writes = gates = searches = 0

    def test(field):
        nonlocal calls, units
        calls += 1
        units += len(field)
        return valid(field)

    plan = Probe(mode == "size") if mode in ("probe", "size") else None
    last = None
    results = []
    for start, fields in requests:
        if mode in ("plain", "anchor"):
            result = direct(fields, test, 0 if mode == "plain" else start)
        elif mode in ("absolute", "retry", "quarter", "rotate"):
            n = len(fields)
            pos = None
            if mode == "quarter" and n:
                pos = (start + n // 4) % n
            elif last is not None and last < n:
                pos = last if mode == "absolute" else (start + last) % n
            if mode == "rotate":
                bad = _reject(fields, test, start if pos is None else pos, n)
            else:
                bad = _prefer(fields, test, start, pos)
            searches += 1
            result = bad < 0
            if mode != "quarter":
                last = None if result else (bad if mode == "absolute" else (bad - start) % n)
                writes += 1
        else:
            rank, before = plan.rank, calls
            result = plan(fields, test, start)
            possible = 0 < rank < len(fields)
            gates += int(possible and plan.limit_size)
            jumped = possible and plan.rank != -2
            hit = jumped and calls == before + 1
            jumps += int(jumped)
            hits += int(hit)
            losses += int(jumped and plan.rank == -1)
            writes += int(rank >= 0 and not hit)
            if rank >= 0 and not hit and plan.rank != -2:
                searches += 2 if jumped and plan.rank != -1 else 1
        results.append(result)
    return tuple(results), calls, units, (jumps, hits, losses, writes, gates, searches)


MODES = ("plain", "anchor", "absolute", "quarter", "retry", "rotate", "probe", "size")


def demo():
    print("case rows verdicts | calls and input units per strategy | probe and size maintenance")
    print("strategies", *MODES)
    print("maintenance = jumps, immediate rejections, paid misses, rank writes, size comparisons, arc searches")
    for name, valid, requests in examples():
        for n in ((1, 2, 4, 5) if len(requests) == 5 else (4,)):
            runs = [measure(mode, valid, requests[:n]) for mode in MODES]
            if any(r[0] != runs[0][0] for r in runs):
                raise AssertionError(name)
            if any(r[1] > runs[1][1] + 1 for r in runs[-2:]):
                raise AssertionError("call bound")
            answers = "".join("Y" if b else "N" for b in runs[0][0])
            print(name, n, answers, *(f"{r[1]}/{r[2]}" for r in runs), runs[-2][3], runs[-1][3])


if __name__ == "__main__":
    demo()
