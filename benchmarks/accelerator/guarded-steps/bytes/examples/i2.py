"""How many paired CRLF, lone LF and lone CR endings occur in a text export?"""


def solve(data, seed):
    previous = -1
    pairs = 0
    lf = 0
    cr = 0
    for x in data:
        if x == 13:
            cr += 1
        elif x == 10:
            if previous == 13:
                pairs += 1
                cr -= 1
            else:
                lf += 1
        previous = x
    return pairs, lf, cr


def control(data, seed):
    paired = data.count(b"\r\n")
    return paired, data.count(b"\n") - paired, data.count(b"\r") - paired
