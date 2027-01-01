"""Running balances, progress records and totals paired with another result."""


def seats(n):
    total = 0
    for i in range(n):
        total += 12 + 2 * i
    return total


def meter_bill(n, threshold):
    total = 0
    for i in range(n):
        if total < threshold:
            total += 2 * i + 3
        else:
            total += i + 1
    return total


def crate_load(n, capacity):
    total = 0
    for i in range(n):
        weight = 2 * i + 1
        if total + weight <= capacity:
            total += weight
    return total


def reward_points(n):
    total = 0
    for i in range(n):
        total += 4 + i + total // 5
    return total


def binary_tree_nodes(n):
    total = 0
    for i in range(n):
        total += total + 1
    return total


def delivery_record(n, milestones):
    total = 0
    for i in range(n):
        total += 3 * i + 1
        milestones.append(total)
    return total


def invoice(n, base):
    total = 0
    for i in range(n):
        last_charge = base + i * i
        total += last_charge
    return total, last_charge


def tray_counts(rows, columns):
    total = 0
    last_row = 0
    for i in range(rows):
        before = total
        for j in range(columns):
            total += 2 * i + j + 1
        last_row = total - before
    return total, last_row


def cases():
    yield seats, (0,), {}
    yield seats, (9,), {}
    yield meter_bill, (7, 8), {}
    yield meter_bill, (7,), {"threshold": 9}
    yield meter_bill, (4, 0), {}
    yield meter_bill, (0, None), {}
    yield meter_bill, (2, None), {}
    yield crate_load, (8, 24), {}
    yield crate_load, (8, 25), {}
    yield crate_load, (5,), {"capacity": 0}
    yield reward_points, (2,), {}
    yield reward_points, (10,), {}
    yield delivery_record, (0, [11]), {}
    yield delivery_record, (6, []), {}
    yield delivery_record, (3,), {"milestones": [0, 2]}
    yield invoice, (1, 0), {}
    yield invoice, (6,), {"base": -2}
    yield invoice, (0, 12), {}
    yield tray_counts, (0, 8), {}
    yield tray_counts, (4, 0), {}
    yield tray_counts, (5, 7), {}
    yield binary_tree_nodes, (1,), {}
    yield binary_tree_nodes, (8,), {}
