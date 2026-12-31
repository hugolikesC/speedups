"""Fixed-width accession fields in a catalogue export."""


def _field(serial):
    return f"{serial:04d} West Wing Collection".ljust(64).encode("ascii")


def example(n):
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("expected 1 <= n <= 4096")
    record = b"CATALOG " + _field(n) + b" ACTIVE "
    first = max(1, n - 1023)
    return record, tuple((0, len(record), _field(i)) for i in range(first, n + 1))
