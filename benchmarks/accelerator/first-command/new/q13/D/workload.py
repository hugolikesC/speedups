"""Net terminal fees for container lots assigned to vessel calls."""


SOURCE = "sum((lot[1] - lot[2]) * fee[1] + lot[2] * fee[2] + lot[3] * fee[3] for lot in manifest for fee in charges if fee[0] == lot[0])"


def direct(data):
    manifest = data["manifest"]
    charges = data["charges"]
    return sum((lot[1] - lot[2]) * fee[1] + lot[2] * fee[2] + lot[3] * fee[3] for lot in manifest for fee in charges if fee[0] == lot[0])


def generate(seed, n):
    state = seed & 0xffffffff

    def pick(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return state * limit >> 32

    def consignment(call, power, first):
        boxes = 1 + pick(24)
        if pick(5) == 0:
            boxes += 24 + pick(72)
        empty = pick(1 + boxes // 3)
        chilled = 0
        if power and first:
            chilled = 1 + pick(boxes - empty)
        elif pick(8) == 0:
            empty = boxes
        elif power:
            chilled = pick(1 + boxes - empty)
        return call, boxes, empty, chilled

    charges = []
    manifest = []
    bookings = []
    call = 10000 + pick(50000)
    while len(charges) < n:
        call += 1
        # All calls pay wharfage. A last unpaired fee covers a vessel
        # using its own crane for one consignment.
        charges.append((call, 600 + pick(651), 300 + pick(301), 0))
        crane = len(charges) < n
        if crane:
            charges.append((call, 4800 + pick(4701), 3000 + pick(1501), 0))

        power = len(charges) < n and pick(5) < 2
        if power:
            charges.append((call, 0, 0, 1700 + pick(2301)))
        contract = len(charges) < n and pick(4) == 0
        if contract:
            charges.append((call, -500 - pick(501), -200 - pick(201), 0))

        manifest.append(consignment(call, power, True))
        if crane:
            # Contract carriers attract more additional consignments.
            bookings.extend([(call, power)] * (3 if contract else 1))

    while len(manifest) < n:
        call, power = bookings[pick(len(bookings))]
        manifest.append(consignment(call, power, False))
    return {"manifest": tuple(manifest), "charges": tuple(charges)}
