"""Count overlapping three-thread color motifs on a letter-coded loom tape."""


def solve(data, seed):
    outer = 65 + seed % 25
    center = outer + 1
    matched = 0
    motifs = 0
    for x in data:
        if x == outer:
            if matched == 2:
                motifs += 1
            matched = 1
        elif x == center and matched == 1:
            matched = 2
        else:
            matched = 0
    return motifs


def control(data, seed):
    color = 65 + seed % 25
    pattern = bytes((color, color + 1, color))
    find = data.find
    at = find(pattern)
    count = 0
    while at >= 0:
        count += 1
        at = find(pattern, at + 2)
    return count
