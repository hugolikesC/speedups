"""An argument's magnitude alone does not tell how many bills to compute.

The same 4096 can be a reference number, a rate, a stride or a day count.
Defaults and two small dimensions can hide work. Invalid calls must still
raise binding errors before any arithmetic, even for an empty range.
"""


def daily(reference, units, growth, price, credit, days=4096):
    return sum((units + day * growth) * price - credit for day in range(days))


def dispatch(first, stop, stride, rate, fee, /):
    return sum(fee + distance * rate for distance in range(first, stop, stride))


def shelf_cost(base, aisle_rate, slot_rate, aisles, slots, discount=0):
    total = 0
    for aisle in range(aisles):
        for slot in range(slots):
            total += base + aisle * aisle_rate + slot * slot_rate - discount
    return total


def office_cost(rooms, desks, phones, extra_rooms, extra_desks, extra_phones,
                room_rate, desk_rate, phone_rate, daily_fee, days=384):
    return sum((rooms + i * extra_rooms) * room_rate
               + (desks + i * extra_desks) * desk_rate
               + (phones + i * extra_phones) * phone_rate + daily_fee
               for i in range(days))


def cases():
    office = (2, 12, 6, 1, 4, 2, 20, 6, 1, 3)
    return [
        (daily, (17, 3, 1, 2, 1), {}),
        (daily, (4096, 3, 1, 2, 1), {"days": 1}),
        (daily, (17, 3, 1, 4096, 1, 3), {}),
        (daily, (10**12, 3, 1, 2, 1, 0), {}),
        (daily, (17, 3, 1, 2, 1, 383), {}),
        (daily, (17, 3, 1, 2, 1, 0), {"days": 4096}),
        (dispatch, (4096, 4099, 1, 2, 3), {}),
        (dispatch, (0, 200, 4096, 2, 3), {}),
        (dispatch, (192, -193, -1, 2, 3), {}),
        (dispatch, (8, 8, 0, 2, 3), {}),
        (dispatch, (8, 8, 1, 2, 3), {"fee": 5}),
        (shelf_cost, (2, 1, 3, 16, 24), {}),
        (shelf_cost, (2, 1, 3, 35, 11), {"discount": 1}),
        (shelf_cost, (2, 1, 3, 0, 4096), {}),
        (shelf_cost, (2, 1, 3, 4096, 0), {}),
        (office_cost, office, {}),
        (office_cost, office + (4096,), {}),
        (office_cost, office[:7], {"days": 385, "daily_fee": 3,
                                   "phone_rate": 1, "desk_rate": 6}),
        (office_cost, office[:-1], {"days": 0}),
        (office_cost, office[:8], {"daily_fee": 3, "phone_rate": 1, "day": 1}),
    ]
