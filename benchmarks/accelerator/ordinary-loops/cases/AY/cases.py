"""Check skipped work, early exits and bonuses paid on loop completion."""


def stack_height(n):
    total = 0
    for i in range(n):
        total += 3 + 2 * i
    return total


def race_points(n, rest_day, withdrawal):
    total = 0
    for i in range(n):
        if i == rest_day:
            continue
        if i == withdrawal:
            break
        total += (i + 1) ** 2
    else:
        total += 10
    return total


def parking_bill(hours, pass_start, pass_end, cap):
    total = 0
    for hour in range(hours):
        if hour >= pass_start:
            if hour < pass_end:
                continue
        if total + hour + 2 > cap:
            break
        total += hour + 2
    return total


def loading_fees(crates, damaged, can_skip, counts):
    total = 0
    for i in range(crates):
        counts[0] += 1
        if i == damaged:
            if can_skip:
                continue
            break
        total += 4 + i
    else:
        counts[1] += 1
    return total


def inspection_points(rows, seats, fault_row, fault_seat):
    total = 0
    for row in range(rows):
        for seat in range(seats):
            if row == fault_row:
                if seat == fault_seat:
                    break
            total += seat + 1
        else:
            total += 2
            continue
        break
    else:
        total += 20
    return total


def delivery_pay(days, cancelled, crew):
    total = 0
    for i in range(days):
        if i >= cancelled:
            break
        total += 8 + i
    else:
        total += 24 // crew
    return total


def cases():
    yield stack_height, (8,), {}
    yield stack_height, (0,), {}
    yield race_points, (5, 2, 2), {}
    yield race_points, (5, 1), {"withdrawal": 4}
    yield race_points, (1, 0, 0), {}
    yield race_points, (4, 3, 0), {}
    yield parking_bill, (9, 1, 4, 14), {}
    yield parking_bill, (6, 1, 4), {"cap": 15}
    yield parking_bill, (7, 0, 7, 3), {}
    yield loading_fees, (5, 2, 0, [0, 0]), {}
    yield loading_fees, (5, 4, 0, [0, 0]), {}
    yield loading_fees, (5, 4, 1), {"counts": [0, 0]}
    yield loading_fees, (0, 0, 0, [7, 3]), {}
    yield inspection_points, (3, 4, 1, 2), {}
    yield inspection_points, (3, 4, 1, 4), {}
    yield inspection_points, (3, 4, 2, 3), {}
    yield inspection_points, (3, 0, 0, 0), {}
    yield inspection_points, (0, 4, 0, 0), {}
    yield delivery_pay, (4, 3, 0), {}
    yield delivery_pay, (4, 4, 0), {}
    yield delivery_pay, (4, 4), {"crew": 3}
    yield delivery_pay, (0, 0, 0), {}
