"""How many pixels of an indexed image use the selected palette entry?"""


def solve(data, seed):
    target = seed % 256
    count = 0
    for x in data:
        if x == target:
            count += 1
    return count


def control(data, seed):
    return data.count(seed % 256)
