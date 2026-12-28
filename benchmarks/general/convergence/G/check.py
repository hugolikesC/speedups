"""Compare the table and the strip calculation with a dot-by-dot renderer."""

from workload import cases, special


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def render(carry, row):
    for coverage in row:
        if coverage == 0:
            carry = 0
        else:
            carry += coverage
            if carry >= 255:
                carry -= 255
    return carry


def replay(table, carry, row):
    for event in row:
        carry = table[event][carry]
    return carry


def verify(label, table, histories):
    expected = tuple(render(start, row) for start, row in histories)
    require(tuple(replay(table, s, row) for s, row in histories) == expected, "table")
    actual = special(label, table, histories)
    require(type(actual) is tuple and all(type(v) is int for v in actual), "result types")
    require(actual == expected, ("strip results", actual, expected))
    return actual


def generated(seed):
    data = cases(seed)
    require(type(data) is dict and len(data) == 1, "case count")
    label, pair = next(iter(data.items()))
    require(type(label) is str and 1 <= len(label) <= 80 and label.isascii()
            and all(c.isalpha() or c in " -" for c in label), "label")
    require(type(pair) is tuple and len(pair) == 2, "payload")
    table, histories = pair
    require(type(table) is tuple and len(table) == 256, "event count")
    for step in table:
        require(type(step) is bytes and len(step) == 255 and max(step) < 255, "states")
    require([i for i, step in enumerate(table) if len(set(step)) == 1] == [0], "reset")
    require(type(histories) is tuple and 8 <= len(histories) <= 128, "history count")
    for history in histories:
        require(type(history) is tuple and len(history) == 2, "history shape")
        start, row = history
        require(type(start) is int and 0 <= start < 255, "incoming carry")
        require(type(row) is bytes and len(row) <= 65_536, "coverage bytes")
    require(32_768 <= sum(len(row) for _, row in histories) <= 262_144, "byte budget")
    require({0 in row for _, row in histories} == {False, True}, "white and shaded rows")
    require(data == cases(seed), "repeatability")
    return label, table, histories


def boundaries(label, table):
    require(verify(label, table, ()) == (), "empty batch")
    examples = (
        (0, b""), (254, b""), (254, b"\x01"), (1, b"\xfe"),
        (200, bytes((100, 0, 240, 40))), (189, b"\xff" * 4),
        (254, b"\0"), (170, b"\xff\0\xff"), (34, b"\0\0\x11"),
        (69, b"\x01\xfe"), (42, b"\x03\0\x80\0\x07"),
    )
    require(verify(label, table, examples) == (0, 254, 0, 0, 25, 189, 0, 0, 17, 69, 7),
            "hand calculations")
    singles = tuple(bytes((event,)) for event in range(256))
    for chunk in (singles[:128], singles[128:]):
        for start in range(255):
            verify(label, table, tuple((start, row) for row in chunk))
        for first in singles:
            verify(label, table, tuple((254, first + second) for second in chunk))
    verify(label, table, (
        (254, b"\x01" * 65_536), (231, b"\xff" * 65_536),
        (177, b"\x02" * 32_767 + b"\0" + b"\xfe" * 32_768),
        (117, bytes(range(256)) * 256),
    ))


def main():
    first, second = generated(1), generated(2)
    require(first[:2] == second[:2] and first[2] != second[2], "seed contract")
    saved = []
    for label, table, histories in (first, second):
        result = verify(label, table, histories)
        saved.append((result, tuple(render(*h) for h in histories)))
        reverse = histories[::-1] + histories[:2]
        require(verify(label, table, reverse) == result[::-1] + result[:2], "order")
        # Splitting a strip must pass exactly the carry needed by its neighbour.
        cuts = tuple((i * 37) % (len(row) + 1) for i, (_, row) in enumerate(histories))
        left = tuple((s, row[:k]) for (s, row), k in zip(histories, cuts))
        middle = verify(label, table, left)
        right = tuple((s, row[k:]) for s, (_, row), k in zip(middle, histories, cuts))
        require(verify(label, table, right) == result, "strip boundary")
    boundaries(first[0], first[1])
    require(all(got == expected for got, expected in saved), "saved answers")
    print("PASS seeds 1 and 2, 65280 transitions, 65536 pixel pairs, empty and split strips, saved replies")


if __name__ == "__main__":
    main()
