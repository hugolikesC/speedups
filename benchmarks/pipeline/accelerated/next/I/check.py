"""Check full reference bytes, rolling alignment and tariff postings."""

import json
from stream import cases


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def reference(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def compare(names, frames, factory):
    expected = [reference(names, row) for row in frames]
    forward, reverse = factory(names), factory(names)
    saved = []
    for i, row in enumerate(frames):
        answer = forward.encode(row)
        require(type(answer) is bytes and answer == expected[i], "forward reply")
        saved.append(answer)
        other = reverse.encode(frames[-i - 1])
        require(type(other) is bytes and other == expected[-i - 1], "reverse reply")
    require(saved == expected, "retained output")
    return sum(map(len, expected))


def history(names, frames):
    require(names == tuple(f"age.{5 * i:04d}m" for i in range(288)), "history labels")
    require(all(0 <= v <= 9 for row in frames for v in row), "one digit per interval")
    for old, new in zip(frames, frames[1:]):
        require(new[1:] == old[:-1], "rolling window alignment")


def ledger(names, frames):
    schedule = ["night"] * 12 + ["shoulder"] * 20 + ["peak"] * 8
    schedule += ["shoulder"] * 4 + ["night"] * 4
    rates = {"night": 12, "shoulder": 20, "peak": 32}
    require(len(names) == 192 and len(frames) == 96, "ledger shape")
    previous = (0,) * len(names)
    for step, row in enumerate(frames):
        period = schedule[step // 2]
        gateway = "AB"[step % 2]
        active = 0
        for i in range(0, len(names), 2):
            band, meter, field = names[i].split("/")
            require(field == "charge" and names[i + 1] == f"{band}/{meter}/energy", "registers")
            charge, energy = row[i:i + 2]
            require(charge == energy * rates[band], "charge in tenths of a cent")
            delta = energy - previous[i + 1]
            if band == period and meter.startswith(gateway):
                active += 1
                require(0 <= delta <= (4 if band == "night" else 12), "interval usage")
            else:
                require(delta == 0, "wrong band or gateway")
        require(active == 16, "gateway size")
        previous = row


def verify(key, sample):
    require(type(sample) is tuple and len(sample) == 3, "sample")
    names, frames, factory = sample
    n = len(names)
    require(type(names) is tuple and 4 <= n <= 800 and len(set(names)) == n, "label count")
    require(all(type(k) is str and len(k) <= 2048 for k in names), "label type")
    require(type(frames) is list and 40 <= len(frames) <= 200, "frame count")
    require(1000 <= n * len(frames) <= 30000 and callable(factory), "slots and factory")
    for row in frames:
        require(type(row) is tuple and len(row) == n, "frame shape")
        require(all(type(v) is int and abs(v) <= 10**18 for v in row), "integer bounds")
    if key == "rolling-consumption":
        history(names, frames)
    else:
        ledger(names, frames)
    total = compare(names, frames, factory)
    require(total < 4 * 1024**2, "output size")
    changed = sum(a != b for x, y in zip(frames, frames[1:]) for a, b in zip(x, y))
    return n, len(frames), changed, total


def boundaries(one_digit, decimal):
    layouts = [
        ('"', "ab", "\n", "\\"),  # equal quoted widths
        ("z", "é", '"', "\\", "\ud800"),  # equal raw widths
        ("0,0]", "%d%d", "%%", "%(x)s", "%*.*d", "\n", "🚀", "\ud83d\ude80",
         "e\u0301", "\\u00e9", "\x00", "", "界" * 2048),
    ]
    layouts.extend(tuple(f"{i:03d},0]" for i in range(n)) for n in (4, 31, 32, 33, 65, 800))
    for names in layouts:
        n = len(names)
        zero = (0,) * n
        digits = tuple(i % 10 for i in range(n))
        limits = (-10**18, 10**18, 0, 9, 10, 99, 100, -1)
        amounts = tuple(limits[i % len(limits)] for i in range(n))
        changes = [zero, (9,) * n, digits, digits[::-1], zero]
        for i in (0, 31, 32, n - 1):
            if i < n:
                changes.append((0,) * i + (7,) + (0,) * (n - i - 1))
        changes.append(zero)
        for order in (names, names[::-1]):
            compare(order, changes, one_digit)
            compare(order, changes + [amounts, amounts, amounts[::-1], zero], decimal)


def main():
    print("seed case labels frames changed_slots output_bytes")
    for seed in (1, 2):
        samples = cases(seed)
        require(type(samples) is dict and set(samples) == {"rolling-consumption", "tariff-ledger"},
                "case names")
        for key, sample in samples.items():
            print(seed, key, *verify(key, sample))
        again = cases(seed)
        require(all(sample[:2] == again[k][:2] for k, sample in samples.items()), "stable data")
    boundaries(samples["rolling-consumption"][2], samples["tariff-ledger"][2])


if __name__ == "__main__":
    main()
