"""How many cartons and unused units result from filling the fuller of two open cartons that can accept each parcel?"""


def solve(data, seed):
    capacity = 255 + seed % 257
    a = 0
    b = 0
    packed = 0
    boxes = 0
    for x in data:
        packed += x
        if a + x <= capacity and (b + x > capacity or a >= b):
            a += x
        elif b + x <= capacity:
            b += x
        else:
            boxes += 1
            if a >= b:
                a = x
            else:
                b = x
    boxes += 1 if a > 0 else 0
    boxes += 1 if b > 0 else 0
    return boxes, boxes * capacity - packed


def control(data, seed):
    capacity = 255 + seed % 257
    # Keep the smaller amount of remaining space first.
    tight = loose = capacity
    sealed = 0
    for size in data:
        if size <= tight:
            tight -= size
        elif size <= loose:
            loose -= size
            if loose < tight:
                tight, loose = loose, tight
        else:
            sealed += 1
            tight = capacity - size
            if tight > loose:
                tight, loose = loose, tight
    boxes = sealed + (tight != capacity) + (loose != capacity)
    return boxes, boxes * capacity - sum(data)
