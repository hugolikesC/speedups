"""Find when startup has logged all four assigned diagnostic codes in any order."""


def solve(data, seed):
    base = seed % 253
    a = 0
    b = 0
    c = 0
    d = 0
    found = 0
    inspected = 0
    for x in data:
        if found < 4:
            inspected += 1
            if x == base:
                a = 1
            elif x == base + 1:
                b = 1
            elif x == base + 2:
                c = 1
            elif x == base + 3:
                d = 1
            found = a + b + c + d
    return inspected if found == 4 else -1, found


def control(data, seed):
    start = seed % 253
    locations = [data.find(code) for code in range(start, start + 4)]
    missing = locations.count(-1)
    if missing:
        return -1, 4 - missing
    return max(locations) + 1, 4
