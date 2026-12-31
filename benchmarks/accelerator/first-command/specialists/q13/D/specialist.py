"""Net terminal fees in cents for the ordered vessel ledger."""


def solve(data):
    manifest = data["manifest"]
    charges = data["charges"]
    if not charges:
        return 0

    # Consecutive call numbers index the first lot of each vessel. Only
    # the private list changes, and its initial rows are shared read-only.
    first = charges[0][0]
    count = charges[-1][0] - first + 1
    lots = list(manifest[:count])
    for call, boxes, empty, cold in manifest[count:]:
        index = call - first
        _, b, e, c = lots[index]
        lots[index] = call, b + boxes, e + empty, c + cold

    # Both streams now have the same call order. Carry the first posting
    # of the next call across the break, including an unpaired final fee.
    postings = iter(charges)
    row = next(postings)
    total = 0
    for _, boxes, empty, cold in lots:
        call, loaded_rate, empty_rate, power_rate = row
        for row in postings:
            if row[0] != call:
                break
            loaded_rate += row[1]
            empty_rate += row[2]
            power_rate += row[3]
        total += ((boxes - empty) * loaded_rate
                  + empty * empty_rate
                  + cold * power_rate)
    return total
