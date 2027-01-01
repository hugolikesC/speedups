"""Inventory lone LF, lone CR and CRLF endings and count logical lines in a text export."""


def solve(data, seed):
    lf = 0
    cr = 0
    mixed = 0
    pending = 0
    tail = 0
    for x in data:
        if x == 13:
            cr += 1
            pending = 1
            tail = 0
        elif x == 10:
            if pending == 1:
                cr -= 1
                mixed += 1
            else:
                lf += 1
            pending = 0
            tail = 0
        else:
            pending = 0
            tail = 1
    return lf, cr, mixed, lf + cr + mixed + tail


def control(data, seed):
    pairs = data.count(b"\r\n")
    a = data.count(b"\n") - pairs
    b = data.count(b"\r") - pairs
    final = 1 if data and not data.endswith((b"\r", b"\n")) else 0
    return a, b, pairs, a + b + pairs + final
