"""How much royalty is payable when a distributor carries fractions of a cent between statements?"""


def solve(seed, n):
    phase = seed % 37
    base = 40 + seed // 37 % 53
    price = 80 + seed // 1961 % 545
    share = 27 + seed // 173 % 151
    gross = 0
    paid = 0
    balance = 0
    for day in range(n):
        copies = base + (phase + day) % 37
        value = copies * price
        gross += value
        balance += value * share
        paid += balance // 1000
        balance = balance % 1000
    return gross, paid, balance


def control(seed, n):
    phase = seed % 37
    base = 40 + seed // 37 % 53
    price = 80 + seed // 1961 % 545
    share = 27 + seed // 173 % 151
    cycles, end = divmod(phase + n, 37)
    extra = cycles * 666 + (end * (end - 1) - phase * (phase - 1)) // 2
    gross = (n * base + extra) * price
    paid, balance = divmod(gross * share, 1000)
    return gross, paid, balance
