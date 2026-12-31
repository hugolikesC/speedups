"""Price alternative trailer and connection packages for rental enquiries."""


SOURCE = "sum(request[2] * (unit[1] + kit[3] + cord[0]) + unit[2] + kit[0] + cord[2] - request[3] for request in enquiries for kit in adapters if request[0] == kit[1] for unit in fleet if kit[2] == unit[3] for cord in leads if cord[1] > request[1])"


def direct(data):
    enquiries = data["enquiries"]
    adapters = data["adapters"]
    fleet = data["fleet"]
    leads = data["leads"]
    return sum(
        request[2] * (unit[1] + kit[3] + cord[0])
        + unit[2] + kit[0] + cord[2] - request[3]
        for request in enquiries
        for kit in adapters if request[0] == kit[1]
        for unit in fleet if kit[2] == unit[3]
        for cord in leads if cord[1] > request[1]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 enquiries")
    state = seed & 0x7FFFFFFF

    def draw(limit):
        nonlocal state
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        return (state >> 10) % limit

    # Fitting fee, tow vehicle socket, trailer plug, daily rental.
    adapters = (
        (300, 1, 21, 60), (425, 2, 21, 85), (450, 1, 23, 95),
        (300, 2, 23, 60), (625, 3, 21, 125), (350, 3, 27, 70),
        (500, 1, 27, 105), (200, 1, 21, 90),
    )[:n]
    # Daily rental, length in centimetres, testing fee, stock code.
    leads = (
        (145, 250, 80, 910), (45, 75, 35, 912), (55, 100, 35, 913),
        (70, 125, 40, 914), (85, 150, 50, 915), (115, 200, 60, 916),
    )[:n]

    # Unit number, daily rental, preparation fee, plug.
    fleet = []
    for i in range((n + 3) // 4):
        tier = draw(5)
        fleet.append((10000 + i, 2400 + 725 * tier, 400 + 100 * tier,
                      (21, 23, 27)[i % 3]))

    # Vehicle socket, routed distance in centimetres, days, voucher value.
    enquiries = []
    for _ in range(n):
        socket = adapters[draw(len(adapters))][1]
        reach = (75, 90, 100, 115, 125, 140, 150, 170, 200, 225)[draw(10)]
        days = (1, 1, 2, 2, 3, 5, 7, 14)[draw(8)]
        voucher = (0, 0, 0, 200, 500)[draw(5)]
        enquiries.append((socket, reach, days, voucher))

    return {"enquiries": tuple(enquiries), "adapters": adapters,
            "fleet": tuple(fleet), "leads": leads}
