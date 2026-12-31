"""Physical row multiplicity and empty branches in ordinary sums."""


def cases():
    orders = ((101, 3, 0, 0), (102, 1, 0, 0), (104, 2, 0, 0))
    lines = ((101, 5, 0, 0), (101, 5, 0, 0), (101, -2, 0, 0),
             (102, 7, 0, 0), (103, 900, 0, 0))
    source = "sum(order[1] * line[1] for order in orders for line in lines if line[0] == order[0])"
    expected = sum(order[1] * line[1] for order in orders for line in lines
                   if line[0] == order[0])
    yield "invoices", source, {"orders": orders, "lines": lines}, expected

    batches = ((3, -7, 0, 0), (5, 4, 0, 0), (1, 100, 0, 0))
    samples = ((2, 0, 0, 0), (4, 0, 0, 0), (1, 0, 0, 0),
               (2, 0, 0, 0), (3, 0, 0, 0), (5, 0, 0, 0))
    source = "sum(batch[1] for batch in batches for sample in samples if batch[0] > sample[0])"
    expected = sum(batch[1] for batch in batches for sample in samples
                   if batch[0] > sample[0])
    yield "fees", source, {"batches": batches, "samples": samples}, expected

    shows = ((7, 2, 0, 0), (8, 5, 0, 0))
    tickets = ((7, 4, 0, 0), (7, 4, 0, 0), (8, -1, 0, 0), (8, 6, 0, 0))
    coupons = ((7, 1, 0, 0), (7, 3, 0, 0), (7, 3, 0, 0), (8, 2, 0, 0))
    source = "sum((ticket[1] - coupon[1]) * show[1] for show in shows for ticket in tickets if show[0] == ticket[0] for coupon in coupons if coupon[0] == show[0])"
    expected = sum((ticket[1] - coupon[1]) * show[1] for show in shows
                   for ticket in tickets if show[0] == ticket[0]
                   for coupon in coupons if coupon[0] == show[0])
    yield "coupons", source, {"shows": shows, "tickets": tickets, "coupons": coupons}, expected

    bills = ((5, 9, 0, 0), (7, -3, 0, 0))
    lots = ((5, 10, 4, 0), (5, 11, -2, 0), (7, 12, 1, 0))
    credits = ((10, -5, 0, 0), (10, 5, 0, 0), (11, 2, 0, 0),
               (12, 9, 0, 0), (12, -4, 0, 0))
    source = "sum(bill[1] + lot[2] * credit[1] for bill in bills for lot in lots if lot[0] == bill[0] for credit in credits if credit[0] == lot[1])"
    expected = sum(bill[1] + lot[2] * credit[1] for bill in bills
                   for lot in lots if lot[0] == bill[0]
                   for credit in credits if credit[0] == lot[1])
    yield "credits", source, {"bills": bills, "lots": lots, "credits": credits}, expected

    teams = ((7, 0, 0, 0), (8, 0, 0, 0))
    members = ((7, 4, 0, 0), (7, 4, 0, 0), (8, 4, 0, 0), (9, 5, 0, 0))
    rooms = ((4, 0, 0, 0), (4, 0, 0, 0))
    source = "sum(11 for team in teams for member in members if team[0] == member[0] for room in rooms if member[1] != room[0])"
    expected = sum(11 for team in teams for member in members
                   if team[0] == member[0] for room in rooms if member[1] != room[0])
    yield "blocked", source, {"teams": teams, "members": members, "rooms": rooms}, expected

    depots = ()
    boxes = ((1, 5, 30, 0), (1, 5, 30, 0), (2, 9, 15, 0))
    source = "sum(box[2] - 4 for depot in depots for box in boxes if box[1] >= depot[0])"
    expected = sum(box[2] - 4 for depot in depots for box in boxes
                   if box[1] >= depot[0])
    yield "vacant", source, {"depots": depots, "boxes": boxes}, expected

    zones = ((5, 8, 0, 0), (6, 4, 0, 0))
    permits = ()
    trips = ((4, 15, 2, 0), (5, 6, 3, 0), (7, 2, 2, 0))
    source = "sum((trip[1] - zone[1]) * trip[2] for zone in zones for permit in permits for trip in trips if trip[0] <= zone[0])"
    expected = sum((trip[1] - zone[1]) * trip[2] for zone in zones
                   for permit in permits for trip in trips if trip[0] <= zone[0])
    yield "permits", source, {"zones": zones, "permits": permits, "trips": trips}, expected

    events = ((50, 7, 15, 0),)
    bookings = ((50, 3, 13, 0), (50, 3, 13, 0), (50, -1, 10, 0))
    seats = ()
    source = "sum(-3 * booking[1] + booking[2] for event in events for booking in bookings if event[0] == booking[0] for seat in seats if seat[0] < event[2])"
    expected = sum(-3 * booking[1] + booking[2] for event in events
                   for booking in bookings if event[0] == booking[0]
                   for seat in seats if seat[0] < event[2])
    yield "seats", source, {"events": events, "bookings": bookings, "seats": seats}, expected
