"""Check complete staffing frames, independent arithmetic and input limits."""

import workload


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def integer(x):
    return type(x) is int and abs(x) < 2**63


def budget(obj):
    text = repr(obj)
    require(text.isascii() and len(text) <= 1024 * 1024, "representation size")


def fields(item):
    rest, incoming = divmod(item, 256)
    rest, outgoing = divmod(rest, 256)
    layout, occupied = divmod(rest, 256)
    loops, houses = divmod(layout % 256, 16)
    return incoming, outgoing, occupied, houses, loops


def independent(item):
    incoming, outgoing, occupied, houses, loops = fields(item)
    desk = 5 * incoming - 10 * (-incoming // 12)
    turns = 8 * outgoing - 6 * (-outgoing // 6)
    total = desk + turns + 8 * loops + occupied
    if houses:
        circuits = 1 - (-occupied // (16 * houses))
        total += circuits * (4 + 12 * houses)
    return total, -(-total // 210)


def fresh(payload):
    require(type(payload) is tuple and len(payload) == 2, "payload")
    initial, frames = payload
    require(type(initial) is tuple and not initial, "initial")
    require(type(frames) is tuple and 8 <= len(frames) <= 48, "frames")
    budget(payload)
    answers = []
    count = 0
    for frame in frames:
        require(type(frame) is tuple and len(frame) == 2, "frame")
        changes, items = frame
        require(type(changes) is tuple and not changes, "changes")
        require(type(items) is tuple and 8 <= len(items) <= 2048, "items")
        count += len(items)
        row = []
        for item in items:
            require(integer(item), ("item", item))
            minutes = workload.score(item)
            require(integer(minutes), ("score", minutes))
            blocks = workload.post(minutes)
            require(integer(blocks), ("post", blocks))
            require((minutes, blocks) == independent(item), ("arithmetic", item))
            row.append(blocks)
        answers.append(tuple(row))
    require(1024 <= count <= 24000, count)
    return tuple(answers)


def exact(reply, expected):
    require(type(reply) is tuple and len(reply) == len(expected), "output shape")
    for i, (row, want) in enumerate(zip(reply, expected)):
        require(type(row) is tuple and all(map(integer, row)), ("result types", i))
        require(row == want, ("frame mismatch", i))
    budget(reply)


def extra():
    # Twelve check-ins, six departures, two washhouses and three loops.
    # The 33rd occupied pitch adds one minute and another 28-minute round.
    hand = (0, 0x3220060C, 0x3221060C, 0x10CA0000,
            0x10CB0000, 0x01000000, 0xFFFFFFFF, 0x3220060C)
    minutes = (0, 236, 265, 210, 211, 16, 4720, 236)
    blocks = (0, 2, 2, 1, 2, 1, 23, 2)
    require(tuple(map(workload.score, hand)) == minutes, "hand minutes")
    require(tuple(map(workload.post, minutes)) == blocks, "hand blocks")

    frames = [((), hand)]
    for houses in range(16):
        items = []
        for occupied in range(256):
            layout = ((occupied % 16) * 16 + houses)
            item = ((layout * 256 + occupied) * 256 + 255 - occupied) * 256 + occupied
            items.append(item)
            endpoint = 16 * (-(-occupied // 16))
            require(workload._washhouses(occupied, houses)
                    == workload._washhouses(endpoint, houses), ("bucket", occupied, houses))
        frames.append(((), tuple(items)))
    high = 2**63 - 1
    frames.append(((), (high, -high, -1, 2**32, 0, -2**32, -1, high)))
    payload = (), tuple(frames)
    expected = fresh(payload)
    result = workload.special(payload)
    exact(result, expected)
    require(result[0] == blocks, "hand reply")
    exact(workload.special(((), tuple(reversed(frames)))), expected[::-1])
    print("Hand example, 4096 occupancy and facility combinations, signed inputs passed")


def main():
    name = workload.label()
    require(type(name) is str and name.isascii() and 1 <= len(name) <= 60, "label")
    require(all(c.isalnum() or c in " -" for c in name), "label characters")
    saved = []
    previous = {}
    for seed in (1, 2):
        data = workload.cases(seed)
        require(type(data) is dict and tuple(data) == ("ordinary", "adverse"), "streams")
        require(workload.label() == name and workload.cases(seed) == data, "replay")
        for mode, payload in data.items():
            if mode in previous:
                require(previous[mode] != payload, ("seed variation", mode))
            previous[mode] = payload
            expected = fresh(payload)
            result = workload.special(payload)
            exact(result, expected)
            saved.append((result, expected))
            items = [x for _, frame in payload[1] for x in frame]
            require(all(0 <= x < 2**32 for x in items), "generated record range")
            distinct = len(set(items))
            require(2 * distinct > len(items), "expected mostly distinct records")
            layouts = {x >> 24 for x in items}
            services = {(((x >> 16) & 255) + 15) // 16 * 16 + ((x >> 24) & 15)
                        for x in items}
            print(seed, mode, "frames", len(result), "items", len(items),
                  "distinct", distinct, "layouts", len(layouts), "service keys", len(services))
        require(workload.cases(seed) == data, "input integrity")
    extra()
    for reply, expected in saved:
        exact(reply, expected)
    print("All generated and retained replies passed")


if __name__ == "__main__":
    main()
