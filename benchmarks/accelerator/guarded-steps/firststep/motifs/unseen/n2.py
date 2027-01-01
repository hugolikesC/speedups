"""Count eligible tournament pairings between distinct clubs, including the host club."""


def solve(data, seed):
    players = seed % 256
    pairs = 0
    for x in data:
        pairs += players * x
        players += x
    return players, pairs


def control(data, seed):
    from operator import mul
    host = seed & 255
    entrants = host + sum(data)
    same_club = host * host + sum(map(mul, data, data))
    return entrants, (entrants * entrants - same_club) // 2
