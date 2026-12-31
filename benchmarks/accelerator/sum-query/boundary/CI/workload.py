"""Alternative reclaimed kits for a picture framing workshop."""


SOURCE = "sum(job[3] - rail[3] - stile[3] - 25 * (rail[2] + stile[2]) - pane[3] - board[3] for job in orders for rail in rails if rail[0] >= job[0] for stile in stiles if job[1] <= stile[0] for pane in glazing if pane[0] == job[2] for board in backing if board[0] == pane[0])"


def direct(data):
    orders = data["orders"]
    rails = data["rails"]
    stiles = data["stiles"]
    glazing = data["glazing"]
    backing = data["backing"]
    return sum(job[3] - rail[3] - stile[3] - 25 * (rail[2] + stile[2]) - pane[3] - board[3]
               for job in orders
               for rail in rails if rail[0] >= job[0]
               for stile in stiles if job[1] <= stile[0]
               for pane in glazing if pane[0] == job[2]
               for board in backing if board[0] == pane[0])


def generate(seed, n):
    # Width and height in millimetres, then a quote for new parts in cents.
    formats = ((100, 150, 590), (130, 180, 690), (150, 200, 765),
               (200, 250, 940), (210, 300, 1090), (300, 400, 1440),
               (400, 500, 1880))
    demand = (0, 1, 1, 1, 2, 2, 2, 2, 3, 3, 4, 4, 5, 6)
    salvage = (0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 4, 5, 6)
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = 48271 * state % 2147483647
        return (state - 1) % limit

    regular = 1 + draw(3)
    data = {name: [] for name in ("orders", "rails", "stiles", "glazing", "backing")}
    for i in range(n):
        # A repeat customer supplies standard kits amid individual returns.
        standard = i % 8 == 0
        code = regular if standard else demand[draw(len(demand))]
        width, height, quote = formats[code]
        data["orders"].append((2 * width + 60, 2 * height + 60, code, quote + draw(61)))

        for axis, name in enumerate(("rails", "stiles")):
            size = regular if standard else salvage[draw(len(salvage))]
            trim = 0 if standard else draw(301) - 130
            length = 2 * formats[size][axis] + 60 + trim
            rack = 1 + draw(12)
            minutes = 1 + draw(11)
            price = 15 + length // 7 + draw(29)
            data[name].append((length, rack, minutes, price))

        for name, charge in (("glazing", 58), ("backing", 24)):
            size = regular if standard else salvage[draw(len(salvage))]
            w, h, _ = formats[size]
            data[name].append((size, w, h, charge + w * h // 1200 + draw(41)))

    # Each rack and order book has its own physical ordering.
    for rows in data.values():
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
    return {name: tuple(rows) for name, rows in data.items()}
