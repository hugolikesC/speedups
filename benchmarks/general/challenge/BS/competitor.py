"""Merge independent byte proposals with a late permission check."""

from itertools import compress


_PRESENT = b"\0" + b"\1" * 255
_CASE = b"\0" * 65 + b"\1" * 26 + b"\0" * 6 + b"\2" * 26 + b"\0" * 133


def _allowed_edits(flags, gate):
    seek = flags.find
    i = seek(1)
    while i != -1:
        if gate[i]:
            yield i
        i = seek(1, i + 1)


def _positions(old, proposed, gate):
    n = len(old)
    if n <= 96:
        return compress(range(n), gate)
    # Mark differing bytes only. The gate stays in its original byte form.
    difference = int.from_bytes(old, 'little') ^ int.from_bytes(proposed, 'little')
    flags = difference.to_bytes(n, 'little').translate(_PRESENT)
    if flags.count(1, 0, 96) >= 12:
        return compress(range(n), gate)
    return _allowed_edits(flags, gate)


def competitor(payload):
    operation, rows = payload
    output = []
    classes = _CASE
    for old, proposed, gate, info in rows:
        if old == proposed:
            output.append(old)
            continue
        # Revisiting an unchanged byte is harmless for all three rules.
        positions = _positions(old, proposed, gate)
        result = bytearray(old)
        if operation == 'order':
            stock, pack = info
            for i in positions:
                v = proposed[i]
                if v <= stock[i] and v % pack[i] == 0:
                    result[i] = v
        elif operation == 'scan':
            for i in positions:
                v = proposed[i]
                reference = info[i]
                if abs(v - reference) < abs(old[i] - reference):
                    result[i] = v
        else:
            for i in positions:
                group = classes[old[i]]
                if group and group == classes[proposed[i]]:
                    result[i] = proposed[i]
        output.append(bytes(result))
    return tuple(output)
