"""Find the largest positive spread from charging and later discharging one unit at hourly power prices."""


def solve(data, seed):
    cheapest = 256
    best = 0
    for x in data:
        if x < cheapest:
            cheapest = x
        elif x - cheapest > best:
            best = x - cheapest
    return best


def control(data, seed):
    low = data.find(0)
    if low >= 0 and data.rfind(255) > low:
        return 255
    best = future = 0
    for price in reversed(data):
        if price >= future:
            future = price
        elif future - price > best:
            best = future - price
    return best
