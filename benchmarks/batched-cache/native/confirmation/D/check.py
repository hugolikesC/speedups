"""Independent schedule expansion and route numbering checks."""

if __package__:
    from .cases import cases
else:
    from cases import cases


def require(ok, context):
    if not ok:
        raise AssertionError(context)


def answer(evaluate, key, expected):
    result = evaluate(key)
    require(type(result) is type(expected) and result == expected, (key, result, expected))


def departures(stop, minute):
    # Enumerate runs from their origins instead of jumping to the next one.
    y, x = divmod(stop, 18)
    row = "H%02d" % (y + 1)
    gap = (10, 12, 15)[y % 3]
    lines = []
    if x < 17:
        lines.append((row + "E", 300, gap, x * 2))
    if x > 0:
        lines.append((row + "W", 305, gap, (17 - x) * 2))
    if x % 3 == 1:
        col = "V%02d" % (x // 3 + 1)
        gap = 12 if x % 6 == 1 else 20
        if y < 11:
            lines.append((col + "S", 300, gap, y * 3))
        if y > 0:
            lines.append((col + "N", 305, gap, (11 - y) * 3))
    events = sorted((t + offset, route) for route, first, every, offset in lines
                    for t in range(first, 23 * 60 + 1, every) if t + offset >= minute)
    return " | ".join("%02d:%02d %s" % (t // 60, t % 60, route)
                      for t, route in events[:3]) or None


def check_boards(evaluate, views):
    require(len(views) == 50, "view count")
    previous = {}
    for i, view in enumerate(views):
        minute = (305, 487, 723, 1042, 1405)[i // 10]
        first = int(view[0].split("@")[0])
        row, col = divmod(first, 18)
        require(0 <= row <= 8 and 0 <= col <= 13, "viewport bounds")
        if i % 10:
            require(abs(row - top) + abs(col - left) == 1, "one-block pan")
        top, left = row, col
        stops = [first + n // 5 * 18 + n % 5 for n in range(20)]
        require(view == [f"{stop}@{minute}" for stop in stops], "stop order")
        for stop, key in zip(stops, view):
            require(previous.get(key) is not key, "reused string object")
            previous[key] = key
            answer(evaluate, key, departures(stop, minute))
    answer(evaluate, "1@312", "05:12 H01E | 05:12 V01S | 05:22 H01E")
    answer(evaluate, "0@1380", "23:00 H01E")
    answer(evaluate, "0@1381", None)


def check_directory(evaluate, pages):
    places = "Arcade Bridge Campus Depot Gardens Market Museum Pier Square".split()
    counts = [0] * 12
    last = ""
    for i, page in enumerate(pages):
        district = page[0][:3]
        require(1 <= len(page) <= 20, "page size")
        if i + 1 < len(pages) and pages[i + 1][0][:3] == district:
            require(len(page) == 20, "short interior page")
        number = int(district[1:])
        require(district == f"R{number:02}" and 1 <= number <= 12, "district")
        counts[number - 1] += len(page)
        for key in page:
            route = int(key[4:])
            require(last < key == f"{district}-{route:02}" and 1 <= route <= 72, key)
            last = key
            # Eight possible destinations per origin. Skip the origin itself.
            src, dst = divmod(route - 1, 8)
            if dst >= src:
                dst += 1
            answer(evaluate, key, key + " " + places[src] + " to " + places[dst])
    require(all(45 <= count <= 63 for count in counts), "routes per district")


def main():
    previous = None
    for seed in (325741, 918353):
        streams = list(cases(seed))
        require(all(type(s) is tuple and len(s) == 3 for s in streams), "stream format")
        require([s[0] for s in streams] == ["d-stop-boards", "d-route-directory"], "names")
        inputs = [s[2] for s in streams]
        require(inputs == [s[2] for s in cases(seed)], "repeatability")
        for i, (_, evaluate, batches) in enumerate(streams):
            require(type(batches) is list and all(type(b) is list and b for b in batches), "lists")
            require(all(type(key) is str for b in batches for key in b), "key types")
            require(450 <= sum(map(len, batches)) <= 1800, "request count")
            require(previous is None or batches != previous[i], "seed variation")
            (check_boards, check_directory)[i](evaluate, batches)
        previous = inputs
    print("Both transit streams passed for both seeds.")


if __name__ == "__main__":
    main()
