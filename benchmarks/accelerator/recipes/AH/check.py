"""Standalone correctness checks for the railway preparation queue."""

import example
from speedups.accelerator import Accelerator


def _plain(value):
    if type(value) is tuple:
        for part in value:
            _plain(part)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def _same(left, right):
    assert type(left) is type(right)
    if type(right) is tuple:
        assert len(left) == len(right)
        for actual, expected in zip(left, right):
            _same(actual, expected)
    else:
        assert left == right


def _exercise(payload, expected):
    before = repr(payload)
    _plain(payload)
    assert len(before.encode("ascii")) < 2 * 1024**2
    _plain(expected)
    assert len(repr(expected).encode("ascii")) < 1024**2
    _same(example.direct(payload), expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        _same(example.integrated(engine, payload), expected)
    assert repr(payload) == before


def _page(marks):
    return "".join(f"09:{i:02d}  R{i:03d}  {mark}  LOCAL\n"
                   for i, mark in enumerate(marks)).encode("ascii")


def _hand():
    low = _page("??" + "a" * 7 + "b")
    high = _page("?" + "b" * 7 + "c" * 13)
    zero = (0, 0, 0)
    ready = (0, 2, 3)
    first = ((low, zero), (high, zero))
    tied = ((_page("abc"), zero), (_page("ac"), zero))
    frames = (
        first,
        ((low, zero), (high, ready)),
        ((_page("a" * 8 + "bb"), (1, 1, 0)), (high, ready)),
        ((b"", zero), (b"", ready)),
        ((_page("a" * 6 + "c" * 7), (1, 0, 1)), (b"", zero)),
        tied,
        tied,
        first,
    )
    frequent = (("High", "Print C", 3, 5), ("Low", "Assign platforms", 2, 4),
                ("Low", "Print A", 2, 4), ("High", "Print B", 2, 4))
    equal = (("Low", "Print A", 1, 3), ("Low", "Print B", 1, 3),
             ("Low", "Print C", 1, 3), ("High", "Print A", 1, 3))
    expected = (
        frequent,
        (("Low", "Assign platforms", 2, 4), ("Low", "Print A", 2, 4),
         ("Low", "Print B", 1, 3), ("High", "Assign platforms", 1, 2)),
        (("Low", "Print A", 1, 3), ("High", "Assign platforms", 1, 2)),
        (),
        (("Low", "Print C", 1, 3),),
        equal, equal, frequent,
    )
    _exercise((("Low", "High"), frames), expected)
    for cut in range(len(high) + 1):
        left = example._scan(high[:cut])
        right = example._scan(high[cut:])
        assert example._merge(left, right) == (1, 0, 7, 13)


def _by_line(payload):
    # Independent calculation from the third column of each timetable.
    stations, frames = payload
    assert 8 <= len(frames) <= 32 and len(set(stations)) == len(stations)
    replies = []
    for frame in frames:
        assert len(frame) == len(stations)
        jobs = []
        for index, (data, stock) in enumerate(frame):
            assert type(data) is bytes
            assert len(stock) == 3 and all(type(n) is int and n >= 0 for n in stock)
            marks = [line.split()[2] for line in data.splitlines()]
            assert all(mark in (b"?", b"a", b"b", b"c") for mark in marks)
            for duty, mark in enumerate((b"?", b"a", b"b", b"c")):
                count = marks.count(mark)
                if duty:
                    remaining = count - 6 * stock[duty - 1]
                    units = -(-remaining // 6)
                    minutes = 2 + units
                    title = "Print " + mark.decode("ascii").upper()
                else:
                    units, minutes, title = count, 2 * count, "Assign platforms"
                if units > 0:
                    detail = (stations[index], title, units, minutes)
                    jobs.append((-minutes, index, duty, detail))
        replies.append(tuple(job[3] for job in sorted(jobs)[:4]))
    return tuple(replies)


def main():
    name = example.label()
    assert type(name) is str and 1 <= len(name) <= 70 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    _hand()
    previous = None
    for seed in (1, 2):
        inputs = example.inputs(seed)
        assert type(inputs) is dict and tuple(inputs) == ("local", "turnover")
        assert inputs["local"] != inputs["turnover"]
        assert inputs == example.inputs(seed)
        for kind, payload in inputs.items():
            if previous:
                assert payload != previous[kind]
            expected = _by_line(payload)
            _exercise(payload, expected)
            data_size = sum(len(data) for frame in payload[1] for data, _ in frame)
            print(seed, kind, "document bytes", data_size,
                  "payload repr", len(repr(payload)), "reply repr", len(repr(expected)))
        assert inputs == example.inputs(seed)
        previous = inputs


if __name__ == "__main__":
    main()
