"""Compare direct replay and the specialist with a coordinate model."""

import workload


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def value_ok(n):
    return type(n) is int and abs(n) < 2**63


def small_ascii(obj):
    encoded = repr(obj)
    return encoded.isascii() and len(encoded) <= 1024 * 1024


def coordinate_model(ticket):
    """Compute distance in metres from the two desk coordinates."""
    mode, address = divmod(ticket, 8192)
    aisle, position = divmod(address, 512)
    bay, shelf = divmod(position, 16)
    _, level = divmod(shelf, 8)
    x, y = 2 * aisle, bay + 1
    desk_x, handling = (0, 10) if mode == 0 else (30, 20)
    walking = 2 * (abs(x - desk_x) + y)
    seconds = walking + handling + (8, 4, 2, 0, 0, 2, 5, 9)[level]
    whole, remainder = divmod(seconds, 15)
    return seconds, whole + int(remainder != 0)


def check_payload(payload):
    require(type(payload) is tuple and len(payload) == 2, "Job shape")
    initial, frames = payload
    require(type(initial) is tuple and not initial, "Unexpected initial fields")
    require(type(frames) is tuple and 8 <= len(frames) <= 48, "Frame count")
    require(small_ascii(payload), "Input representation")
    total = 0
    direct = []
    for frame in frames:
        require(type(frame) is tuple and len(frame) == 2, "Frame shape")
        changes, items = frame
        require(type(changes) is tuple and not changes, "Unexpected edits")
        require(type(items) is tuple and 8 <= len(items) <= 2048, "Ticket count")
        total += len(items)
        values = []
        for ticket in items:
            require(value_ok(ticket) and 0 <= ticket < 16384, ("Ticket", ticket))
            raw = workload.score(ticket)
            value = workload.post(raw)
            require(value_ok(raw) and value_ok(value), "Score and result types")
            require((raw, value) == coordinate_model(ticket), ("Route or rounding", ticket))
            values.append(value)
        direct.append(tuple(values))
    require(1024 <= total <= 24000, "Job size")
    expected = tuple(direct)
    actual = workload.special(payload)
    require(type(actual) is tuple and len(actual) == len(frames), "Result shape")
    require(small_ascii(actual), "Output representation")
    for i, (got, want) in enumerate(zip(actual, expected)):
        require(type(got) is tuple and all(map(value_ok, got)), ("Result types", i))
        require(got == want, ("Wrong frame", i))
    return actual, expected


def edges():
    # Both sides, a repeat, a rounding boundary and the longest route.
    items = (3, 11, 0, 35, 14851, 8199, 8695, 3)
    seconds = (12, 12, 20, 16, 30, 91, 153, 12)
    units = (1, 1, 2, 2, 2, 7, 11, 1)
    require(tuple(map(workload.score, items)) == seconds, "Example times")
    require(tuple(map(workload.post, seconds)) == units, "Example units")
    # Embed the small example in legal batches with uneven lengths.
    repeats = (1, 7, 8, 14, 15, 16, 25, 42)
    frames = tuple(((), items * n) for n in repeats)
    result, _ = check_payload(((), frames))
    require(result == tuple(units * n for n in repeats), "Example order")

    # Cover every legal address with maximum-size frames.
    all_codes = tuple(((), tuple(range(start, start + 2048)))
                      for start in range(0, 16384, 2048))
    check_payload(((), all_codes))


def main():
    name = workload.label()
    require(type(name) is str and 1 <= len(name) <= 60 and name.isascii()
            and all(c.isalnum() or c in " -" for c in name), "Label")
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = workload.cases(seed)
        require(type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse"), "Cases")
        for kind, payload in jobs.items():
            if previous is not None:
                require(previous[kind] != payload, ("Unchanged data", kind))
            actual, expected = check_payload(payload)
            saved.append((actual, expected))
            initial, frames = payload
            reverse = workload.special((initial, frames[::-1]))
            require(reverse == expected[::-1], "Frame-order dependence")
            tickets = [x for _, items in frames for x in items]
            distinct_units = {unit for answer in actual for unit in answer}
            print(seed, kind, "frames", len(frames), "tickets", len(tickets),
                  "distinct", len(set(tickets)), "units", len(distinct_units))
        require(jobs == workload.cases(seed) and name == workload.label(),
                "Generation or input stability")
        previous = jobs
    edges()
    require(all(reply == truth for reply, truth in saved), "Earlier results changed")
    print("PASS both seeds, both streams, reversed frames, hand example and all 16384 tickets")


if __name__ == "__main__":
    main()
