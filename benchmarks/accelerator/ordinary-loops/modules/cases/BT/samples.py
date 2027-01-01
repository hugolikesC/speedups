"""Distinguish module totals from methods, local helpers and documented examples."""


def cases():
    method_first = b"""class Roll:
    def length(self, n):
        size = 0
        for i in range(n):
            size += i + 1
        return size


def length(n):
    size = 0
    for i in range(n):
        size += 2 * i
    return size
"""
    function_first = b"""def points(n):
    value = 3
    for i in range(n):
        value += i * i
    return value


class Round:
    def points(self, n):
        return 2 * n
"""
    local_helper = b"""class Packing:
    def estimate(self, n):
        def bags(n):
            count = 0
            for i in range(n):
                count += 1 + i
            return count

        return bags(n) + 1


def bags(n):
    count = 0
    for i in range(n):
        count += 1 + i
    return count
"""
    example = b'''class Rack:
    """An example of the old capacity rule.

def slots(n):
    return 4 * n

The current rule leaves space between shelves.
"""
    def slots(self, n):
        return 3 * n


def slots(n):
    total = 0
    for shelf in range(n):
        total += shelf + 3
    return total
'''
    nested_class = b"""class Ledger:
    class Page:
        def sum_rows(self, n):
            s = 0
            for row in range(n):
                s += row
            return s

    def sum_rows(self, n):
        return n + 1
"""
    common_prefix = (
        b"class Strip:\r\n"
        b"    def cost(self, n):\r\n"
        b"        return n * 5\r\n"
        b"\r\n"
        b"def costs(n):\r\n"
        b"    amount = 0\r\n"
        b"    for index in range(n):\r\n"
        b"        amount += index + 5\r\n"
        b"    return amount"
    )
    return (
        (method_first, 2, "length"),
        (method_first, 9, "length"),
        (function_first, 1, "points"),
        (function_first, 9, "points"),
        (local_helper, 3, "bags"),
        (local_helper, 12, "bags"),
        (example, 4, "slots"),
        (example, 13, "slots"),
        (nested_class, 3, "sum_rows"),
        (nested_class, 9, "sum_rows"),
        (common_prefix, 5, "cost"),
        (common_prefix, 5, "costs"),
    )
