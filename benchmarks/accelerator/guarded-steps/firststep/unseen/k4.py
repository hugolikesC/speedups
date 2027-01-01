"""Track accepted purchases, change paid and excess quarters in a seventy-five-cent vending machine."""


def solve(seed, n):
    stream = seed
    capacity = 24 + seed % 21
    coins = capacity // 2
    accepted = 0
    returned = 0
    collected = 0
    for i in range(n):
        stream = stream * 48271 % 2147483647
        payment = stream % 10
        if payment < 4:
            accepted += 1
            coins += 3
            if coins > capacity:
                collected += coins - capacity
                coins = capacity
        else:
            change = 1 if payment < 9 else 5
            if coins >= change:
                coins -= change
                returned += change
                accepted += 1
    return accepted, returned, collected, coins


def control(seed, n):
    cost = (-3, -3, -3, -3, 1, 1, 1, 1, 1, 5)
    stream = seed
    cap = 24 + seed % 21
    stock = cap // 2
    declined = added = paid = 0
    for _ in range(n):
        stream = 48271 * stream % 2147483647
        debit = cost[stream % 10]
        if debit > stock:
            declined += 1
        elif debit > 0:
            stock -= debit
            paid += debit
        else:
            added += 3
            stock += 3
            if stock > cap:
                stock = cap
    excess = cap // 2 + added - paid - stock
    return n - declined, paid, excess, stock
