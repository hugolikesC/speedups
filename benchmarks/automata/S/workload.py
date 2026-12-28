"""Count completed lines for priority parcels held during live operation."""

from random import Random


def _tables():
    transitions, costs = [], []
    for state in range(16):
        flags = state & 7  # priority, hold, test
        row = [flags] * 256
        row[10] = 0
        row[64] = flags | 8  # @ arms the following byte, including after another @.
        if state & 8:
            for bit, yes, no in ((1, b"P", b"S"), (2, b"H", b"R"), (4, b"T", b"L")):
                row[ord(yes)] = flags | bit
                row[ord(no)] = flags & ~bit
        weights = [0] * 256
        weights[10] = int(flags == 3)
        transitions.append(tuple(row))
        costs.append(tuple(weights))
    return tuple(transitions), tuple(costs)


# Map each significant symbol to its own bit in a byte.
_SYMBOLS = b"\n@PSHRTL"
_CODES = bytes(128 >> _SYMBOLS.index(x) if x in _SYMBOLS else 0 for x in range(256))
_FLIP = bytes.maketrans(b"PSHRTL", b"SPRHLT")
_BLOCK = 4096


def _run(data, start, stop, state=0):
    """Use three independent integer carries to propagate last-setting flags."""
    score = 0
    for pos in range(start, stop, _BLOCK):
        chunk = data[pos:min(pos + _BLOCK, stop)].translate(_CODES)
        width = len(chunk) * 8
        word = int.from_bytes(chunk, "little")
        high = int.from_bytes(b"\x80" * len(chunk), "little")
        lf = word & high
        armed = ((word << 9) | ((state & 8) << 4)) & high
        path = ((1 << width) - 1) ^ lf

        # A high bit set to zero stops the incoming carry. Adding at a high
        # bit set to one starts a carry. LF records the old carry and stops it.
        priority = (path ^ (armed & (word << 3))) + (armed & (word << 2)) + (state & 1)
        hold = (path ^ (armed & (word << 5))) + (armed & (word << 4)) + ((state >> 1) & 1)
        test = (path ^ (armed & (word << 7))) + (armed & (word << 6)) + ((state >> 2) & 1)
        score += (lf & priority & hold & ~test).bit_count()
        state = ((priority >> width) | ((hold >> width) << 1) |
                 ((test >> width) << 2) | (8 if chunk[-1] == 64 else 0))
    return state, score


def _flags(data, start, stop):
    """Within one line only the rightmost tag in each pair matters."""
    find = data.rfind
    priority = find(b"@P", start, stop) > find(b"@S", start, stop)
    hold = find(b"@H", start, stop) > find(b"@R", start, stop)
    test = find(b"@T", start, stop) > find(b"@L", start, stop)
    return int(priority) | (hold << 1) | (test << 2)


class _Log:
    def __init__(self, initial):
        self.doc = bytearray(initial)
        self.answer = _run(initial, 0, len(initial))

    def value(self):
        return self.answer

    def replace(self, start, stop, data):
        doc = self.doc
        n = len(doc)
        state, total = self.answer
        delta = len(data) - (stop - start)
        if not delta and doc.startswith(data, start):
            return self.answer
        if start == n:
            state, extra = _run(data, 0, len(data), state)
            doc.extend(data)
            self.answer = state, total + extra
            return self.answer

        # A splice without line breaks affects only one record.
        left = doc.rfind(b"\n", 0, start) + 1
        if b"\n" not in data and doc.find(b"\n", start, stop) < 0:
            lf = doc.find(b"\n", stop)
            if lf < 0:
                doc[start:stop] = data
                flags = _flags(doc, left, len(doc))
                self.answer = flags | (8 if doc.endswith(b"@") else 0), total
            else:
                old = _flags(doc, left, lf) == 3
                doc[start:stop] = data
                new = _flags(doc, left, lf + delta) == 3
                self.answer = state, total - old + new
            return self.answer

        # If both versions end this edit at a record boundary, the suffix
        # already starts in state zero. Otherwise include its first LF.
        was_reset = stop == 0 or doc[stop - 1] == 10
        now_reset = data.endswith(b"\n") or (not data and start == left)
        if was_reset and now_reset:
            right, stable = stop, True
        else:
            lf = doc.find(b"\n", stop)
            right, stable = (lf + 1, True) if lf >= 0 else (n, False)
        if 2 * (right - left) >= n:
            # Scanning the rest of the new document costs no more bytes than
            # re-reading the old window to subtract its contribution.
            doc[start:stop] = data
            self.answer = _run(doc, 0, len(doc))
        else:
            old = _run(doc, left, right)[1]
            doc[start:stop] = data
            tail, new = _run(doc, left, right + delta)
            self.answer = (state if stable else tail), total - old + new
        return self.answer


def special(initial, transitions, costs):
    return _Log(initial)


def cases(seed: int):
    rand = Random(seed).random

    def draw(limit):
        return int(rand() * limit)

    def record(seq):
        tier = b"@S" if draw(3) else b"@P"
        status = b"@R" if draw(4) else b"@H"
        mode = b"@L" if draw(10) else b"@T"
        return b"%08d ch=%02d crate=%06d %s %s %s bay=%02d mass=%04d\n" % (
            seq, 1 + draw(24), draw(1000000), tier, status, mode, 1 + draw(40), draw(9000))

    rows = [record(i) for i in range(1024)]
    initial = b"".join(rows)
    edits = []

    def offset(i):
        return sum(map(len, rows[:i]))

    def change(i, col, size, payload):
        pos = offset(i) + col
        edits.append((pos, pos + size, payload))
        rows[i] = rows[i][:col] + payload + rows[i][col + size:]

    seq = len(rows)
    for _ in range(12):
        # A scanner upload breaks immediately after a marker in the last row.
        count = 24 + draw(25)
        batch = [record(i) for i in range(seq, seq + count)]
        seq += count
        last = batch[-1]
        split = last.index(b"@") + 1 + 3 * draw(3)
        first = b"".join(batch[:-1]) + last[:split]
        end = offset(len(rows))
        edits.append((end, end, first))
        end += len(first)
        edits.append((end, end, last[split:]))
        rows.extend(batch)

        # A new exception, an older tag correction and an explicit override.
        i = 1024 + draw(4)
        col = rows[i].index(b"@")
        tags = b"@P @R @L" if rows[i][col:col + 8] == b"@P @H @L" else b"@P @H @L"
        change(i, col, 8, tags)
        i = 64 + draw(400)
        col = rows[i].index(b"@") + 1 + 3 * draw(3)
        old = rows[i][col:col + 1]
        change(i, col, 1, old.translate(_FLIP))
        i = 512 + draw(480)
        change(i, len(rows[i]) - 1, 0, b" @R" if draw(2) else b" @P @H @L")

        # Roll back a run of parcels and replay it with a corrected mode tag.
        i = len(rows) - 8 - draw(12)
        col = rows[i].index(b"@") + 7
        cut = offset(i) + col
        edits.append((cut, offset(len(rows)), b""))
        mode = b"T" if rows[i][col] == ord("L") else b"L"
        rows[i] = rows[i][:col] + mode + rows[i][col + 1:]
        edits.append((cut, cut, rows[i][col:] + b"".join(rows[i + 1:])))

        # Retire the oldest complete records to keep the rolling log bounded.
        edits.append((0, offset(count), b""))
        del rows[:count]
    transitions, costs = _tables()
    return {"parcel-hold-log": (initial, transitions, costs, edits)}
