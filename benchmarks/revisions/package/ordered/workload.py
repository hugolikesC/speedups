"""Track dry spells in successive revisions of a daily rainfall ledger."""

import re
from random import Random


_MARKER = re.compile(rb"\t([DWM])\n")


def _stats(flags):
    # Split at both wet and missing observations. Empty pieces are not spells.
    spells = flags.replace(b"M", b"W").split(b"W")
    best = max(spells, key=len)
    return (len(flags), flags.count(b"W"), flags.count(b"M"),
            len(spells) - spells.count(b""), len(spells[0]), len(spells[-1]),
            len(best), flags.find(best) if best else -1)


def scan(data):
    flags = b"".join(_MARKER.findall(data))
    return data[:2], data[-2:], _stats(flags)


def _combine(a, b):
    n, wet, missing, runs, head, tail, best, start = a
    m, wet2, missing2, runs2, head2, tail2, best2, start2 = b
    # Consider candidates in chronological order, keeping the first tie.
    if tail + head2 > best:
        best, start = tail + head2, n - tail
    if best2 > best:
        best, start = best2, n + start2
    return (n + m, wet + wet2, missing + missing2,
            runs + runs2 - int(tail > 0 and head2 > 0),
            head + head2 if head == n else head,
            tail2 + tail if tail2 == m else tail2, best, start)


def merge(a, b):
    first, last, left = a
    head, tail, right = b
    # Each side retains fewer than three bytes. A match must span the cut.
    match = _MARKER.search(last + head)
    if match:
        left = _combine(left, _stats(match.group(1)))
    return (first + head)[:2], (last + tail)[-2:], _combine(left, right)


def reference(data):
    """Replay complete lines without the marker search or summary operations."""
    n = wet = missing = spells = leading = active = best = 0
    start = -1
    for line in data.split(b"\n")[:-1]:
        if line.endswith(b"\tD"):
            if active == 0:
                spells += 1
            active += 1
            if leading == n:
                leading += 1
            if active > best:
                best = active
                start = n + 1 - active
        elif line.endswith(b"\tW"):
            wet += 1
            active = 0
        elif line.endswith(b"\tM"):
            missing += 1
            active = 0
        else:
            continue
        n += 1
    return data[:2], data[-2:], (n, wet, missing, spells, leading, active, best, start)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def observation(previous):
        x = draw(100)
        if x < 5:
            return b"M"
        return b"D" if x < (80 if previous == b"D" else 45) else b"W"

    def record(gauge, day, flag, source):
        amount = b"NA"
        if flag != b"M":
            tenths = 0 if flag == b"D" else 1 + draw(350)
            amount = b"%d.%d" % divmod(tenths, 10)
        return b"gauge-%03d\tday-%05d\t%s\t%s\t%s\n" % (gauge, day, amount, source, flag)

    documents = []
    for site in range(2):
        # Switching sites replaces the open ledger in full.
        gauge = 100 + 400 * site + draw(400)
        days = 820 + draw(121)
        gap = 40 + draw(days - 80)
        rows = []
        previous = b"M"
        for day in range(days):
            flag = b"M" if gap <= day < gap + 9 else observation(previous)
            rows.append(record(gauge, day, flag, b"auto"))
            previous = flag
        documents.append(b"".join(rows))

        # Enter recovered readings for a contiguous outage.
        for day in range(gap, gap + 9):
            flag = b"D" if draw(10) < 6 else b"W"
            rows[day] = record(gauge, day, flag, b"manual")
            documents.append(b"".join(rows))

        # A feed can deliver the end of a new row in a separate write.
        for _ in range(6):
            row = record(gauge, len(rows), observation(rows[-1][-2:-1]), b"auto")
            rows.append(row[:-(1 + draw(2))])
            documents.append(b"".join(rows))
            rows[-1] = row
            documents.append(b"".join(rows))

        # Review small batches of observations scattered through the archive.
        for _ in range(6):
            for _ in range(3 + draw(6)):
                day = draw(len(rows))
                old = rows[day][-2:-1]
                flag = b"M" if old == b"W" else (b"W" if old == b"D" else b"D")
                rows[day] = record(gauge, day, flag, b"review")
            documents.append(b"".join(rows))
    return {"dry-spell-ledger": (scan, merge, documents)}
