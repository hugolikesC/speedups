"""Long mixed batches paired with a single invalid final request."""

import json


LOTS = "sum(lot[1]*fee[1]+lot[2]*fee[2]-lot[3]*fee[3] for lot in loads for fee in rates if fee[0]==lot[0])"
DELAYS = "sum((i-j)*(i-j) for i in range(n) for j in range(i+1))"


def _encode(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _group(k, variant):
    n = k if k < 27 else 10**15 - (31 - k)
    sign = 1 if (k + variant) % 2 else -1
    amount = (k - 15) * (variant + 1) if k < 31 else sign * 10**6
    change = sign * 10**6

    # Each identical lot contributes 3*amount + 7. Key 8 contributes
    # -11 once and key 9 does not match a price.
    loads = [[7, amount, 2, 1], [7, amount, 2, 1], [8, 3, -1, 0], [9, -4, 0, 1]]
    rates = [[7, 4, 3, -1], [7, -1, 1, 2], [8, -2, 5, 0]]
    invoice = ["sum", LOTS, {"loads": loads, "rates": rates}]

    # Delay d occurs n-d times in the triangle.
    window = ["ranges", DELAYS, {"n": n}]
    squared = n * n * (n * n - 1) // 12

    # Each pair restores the starting amount after adding both old amounts
    # to the running total. An odd final update starts with the original.
    initial = 11 - k
    schedule = [[[1, 0, change], [1, 1, 0]], [[1, 0, -change], [1, 1, 0]]]
    shifts = ["step", "", [[amount, initial], schedule, n]]
    balances = [amount + (n % 2) * change, initial + n * amount + (n // 2) * change]

    # Ticket zero hands off to a three-ticket rotation.
    def rotation(count):
        turns, left = divmod(count, 3)
        total = turns * (change - 4) + (0, change, change - 7)[left]
        return [1 + left, total]

    queries = [[0, 0], [0, n], [1, n], [3, 2], [0, n]]
    first = rotation(n - 1) if n else [0, 0]
    if n:
        first[1] += amount
    replies = [[0, 0], first, rotation(n), [2, change + 3], first]
    if k == 5:
        queries = []
        replies = []
    replay = ["walk", "", [[1, 2, 3, 1], [amount, change, -7, 3], queries]]
    return ((invoice, 6 * amount + 3), (window, squared), (shifts, balances), (replay, replies))


def cases():
    result = []
    labels = (("lots", "badlot"), ("windows", "badstop"),
              ("shifts", "badrow"), ("walks", "badtick"))
    for variant, (valid, invalid) in enumerate(labels):
        records = []
        for k in range(31):
            group = _group(k, variant)
            cut = (k + variant) % 4
            records.extend(group[cut:] + group[:cut])
        records.extend(_group(31, variant)[:variant + 1])

        newline = b"\r\n" if variant % 2 else b"\n"
        ending = newline if variant < 2 else b""
        lines = [_encode(job) for job, _ in records]
        prefix = newline.join(lines[:-1]) + newline
        stdout = b"".join(_encode(answer) + b"\n" for _, answer in records)
        result.append((valid, prefix + lines[-1] + ending, stdout))

        # Preserve valid JSON, line framing and every preceding byte.
        damaged = json.loads(lines[-1])
        data = damaged[2]
        if variant == 0:
            data["rates"][-1].append(0)
        elif variant == 1:
            data["n"] += 1
        elif variant == 2:
            data[1][-1][-1].pop()
        else:
            data[2][-1][-1] = -1
        result.append((invalid, prefix + _encode(damaged) + ending, None))
    return tuple(result)
