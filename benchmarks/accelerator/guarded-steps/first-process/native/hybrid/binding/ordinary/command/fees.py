def fee(n, price):
    total = 0
    for position in range(n):
        if position < 100:
            total += price
        else:
            total += price + 3
    return total
