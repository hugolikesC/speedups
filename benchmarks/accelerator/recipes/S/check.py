"""Compare whole schedules and audit every allocation against its desk sheets."""

import re

import example
from speedups.accelerator import Accelerator


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def plain(value):
    if type(value) is tuple:
        return all(plain(item) for item in value)
    return type(value) in (bytes, int)


def hand():
    plan = ((b"J1", b"A3", b"DRILL", 2, 6), (b"J2", b"A3", b"PRESS", 3, 4),
            (b"J3", b"B1", b"DRILL", 1, 5), (b"J4", b"B1", b"PRESS", 2, 3))
    orders = (b"request J1 = 3 kits\nrequest J2 = 3 kits\n"
              b"request J3 = 4 kits\nrequest J4 = 5 kits\n")
    small = orders.replace(b"J1 = 3", b"J1 = 1")
    stock = b"stock A3 = 10 blanks\nstock B1 = 6 blanks\n"
    low = stock.replace(b"10", b"1")
    open_slots = b"booked DRILL = 4 min\nbooked PRESS = 5 min\n"
    late = b"booked DRILL = 30 min\nbooked PRESS = 27 min\n"
    frames = ((orders, stock, open_slots), (small, stock, open_slots),
              (small, low, late), (orders, low, late),
              (orders, stock.replace(b"10", b"19"), open_slots),
              (orders, stock.replace(b"10", b"21"), open_slots),
              (orders, stock, open_slots),
              (b"Desk receipt\n" + orders, stock, open_slots),
              (small + stock + open_slots,), (orders, low, late))
    first = ((b"J1", b"A3", b"DRILL", 3, 0, 6, 4, 22),
             (b"J2", b"A3", b"PRESS", 1, 2, 3, 5, 9),
             (b"J3", b"B1", b"DRILL", 1, 3, 1, 22, 27),
             (b"J4", b"B1", b"PRESS", 2, 3, 4, 9, 15))
    shorter = ((b"J1", b"A3", b"DRILL", 1, 0, 2, 4, 10),
               (b"J2", b"A3", b"PRESS", 2, 1, 6, 5, 13),
               (b"J3", b"B1", b"DRILL", 4, 0, 4, 10, 30),
               (b"J4", b"B1", b"PRESS", 1, 4, 2, 13, 16))
    blocked = ((b"J1", b"A3", b"DRILL", 0, 1, 0, 30, 30),
               (b"J2", b"A3", b"PRESS", 0, 3, 0, 27, 27),
               (b"J3", b"B1", b"DRILL", 0, 4, 0, 30, 30),
               (b"J4", b"B1", b"PRESS", 1, 4, 2, 27, 30))
    more_waiting = ((b"J1", b"A3", b"DRILL", 0, 3, 0, 30, 30),) + blocked[1:]
    restocked = (first[0], (b"J2", b"A3", b"PRESS", 3, 0, 9, 5, 17),
                 first[2], (b"J4", b"B1", b"PRESS", 2, 3, 4, 17, 23))
    return ((30, plan), frames), (first, shorter, blocked, more_waiting,
                                  restocked, restocked, first, first, shorter, more_waiting)


def audit(payload, replies):
    (window, plan), frames = payload
    require(len(frames) == len(replies), "missing frame")
    units = {b"request": b"kits", b"stock": b"blanks", b"booked": b"min"}
    for pages, board in zip(frames, replies):
        fields = {}
        for page in pages:
            for line in page.splitlines():
                words = line.split()
                if not words or words[0] not in units:
                    continue
                kind, name, equals, number, unit = words
                require(equals == b"=" and units[kind] == unit, "invalid desk row")
                require((kind, name) not in fields, "duplicate field")
                fields[kind, name] = int(number)
        require(len(board) == len(plan), "missing job")
        for order, row in zip(plan, board):
            job, shelf, tool, blanks, minutes = order
            require(row[:3] == order[:3], "priority or assignment")
            made, wait, pulled, start, end = row[3:]
            require(made >= 0 and wait >= 0 and made + wait == fields[b"request", job],
                    "request accounting")
            require(pulled == made * blanks and pulled <= fields[b"stock", shelf], "bin use")
            require(start == fields[b"booked", tool] and 0 <= start <= end <= window
                    and end - start == made * minutes, "reservation")
            fields[b"stock", shelf] -= pulled
            fields[b"booked", tool] = end
            require(not wait or fields[b"stock", shelf] < blanks or end + minutes > window,
                    "another whole kit would fit")


def check(payload, expected=None):
    require(plain(payload) and 8 <= len(payload[1]) <= 32, "payload structure")
    before = repr(payload).encode()
    require(len(before) < 2 * 1024**2, "payload size")
    result = example.direct(payload)
    require(plain(result) and (expected is None or result == expected), "direct answer")
    require(any(board != result[0] for board in result[1:]), "constant schedule")
    size = len(repr(result).encode())
    require(size < 1024**2, "reply size")
    audit(payload, result)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        got = example.integrated(engine, payload)
        require(plain(got) and got == result, "integrated answer or type")
    require(repr(payload).encode() == before, "input mutation")
    return len(before), size


def main():
    require(re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label()), "label")
    check(*hand())
    seen = []
    for seed in (1, 2):
        streams = example.inputs(seed)
        require(tuple(streams) == ("local", "turnover"), "stream names")
        require(streams == example.inputs(seed), "generation")
        repeats = {}
        for name, payload in streams.items():
            require(payload not in seen, "identical streams")
            seen.append(payload)
            frames = payload[1]
            repeats[name] = sum(a == b for old, new in zip(frames, frames[1:])
                                for a, b in zip(old, new))
            raw = sum(len(page) for frame in frames for page in frame)
            require(40 * 1024 <= raw <= 300 * 1024, "document volume")
            data_size, reply_size = check(payload)
            print(seed, name, "raw bytes", raw, "repr bytes", data_size, reply_size,
                  "unchanged adjacent sheets", repeats[name])
        require(repeats["local"] > repeats["turnover"], "missing locality contrast")
    print("PASS hand and four generated streams in four modes")


if __name__ == "__main__":
    main()
