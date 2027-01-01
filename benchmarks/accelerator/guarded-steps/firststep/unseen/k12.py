"""Count and total packed two-digit meter readings while flagging invalid decimal nibbles."""


def solve(data, seed):
    valid = 0
    invalid = 0
    total = 0
    for x in data:
        tens = x // 16
        units = x % 16
        if tens > 9 or units > 9:
            invalid += 1
        else:
            valid += 1
            total += 10 * tens + units
    return valid, total, invalid


def control(data, seed):
    decode = bytes(10 * a + b if a < 10 and b < 10 else 255 for a in range(16) for b in range(16))
    readings = data.translate(decode)
    errors = readings.count(255)
    return len(data) - errors, sum(readings) - errors * 255, errors
