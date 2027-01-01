"""Count valid Unicode scalars and discarded bytes while recovering a damaged UTF-8 export."""


def solve(data, seed):
    left = 0
    buffered = 0
    low = 128
    high = 191
    valid = 0
    bad = 0
    for x in data:
        taken = 0
        if left > 0:
            if x >= low and x <= high:
                taken = 1
                left -= 1
                buffered += 1
                low = 128
                high = 191
                if left == 0:
                    valid += 1
                    buffered = 0
            else:
                bad += buffered
                left = 0
                buffered = 0
        if taken == 0:
            if x < 128:
                valid += 1
            elif x >= 194 and x <= 244:
                buffered = 1
                low = 128
                high = 191
                if x < 224:
                    left = 1
                elif x < 240:
                    left = 2
                    if x == 224:
                        low = 160
                    elif x == 237:
                        high = 159
                else:
                    left = 3
                    if x == 240:
                        low = 144
                    elif x == 244:
                        high = 143
            else:
                bad += 1
    return valid, bad + buffered


def control(data, seed):
    try:
        return len(data.decode("utf-8")), 0
    except UnicodeDecodeError:
        valid = len(data.decode("utf-8", "ignore"))
        preserved = len(data.decode("utf-8", "surrogateescape"))
        return valid, preserved - valid
