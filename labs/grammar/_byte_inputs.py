"""Input invariants shared by the byte-record codecs and dictionary search."""

from operator import index


def exact_bytes(value, message="expected bytes"):
    """Use the actual bytes payload, independent of subclass hooks."""
    if type(value) is bytes:
        return value
    if not issubclass(type(value), bytes):
        raise TypeError(message)
    # bytes(value), ordinary slicing and even the buffer protocol can
    # invoke subclass methods. Call the built-in implementation directly.
    # bytes.__bytes__ is absent on CPython 3.10.
    return bytes.__getitem__(value, slice(None))


def entry_limit(value):
    """Validate the number of cache entries before any empty fast path."""
    if value is None:
        return None
    if type(value) is bool:
        raise TypeError("max_entries must be a nonnegative integer or None")
    limit = index(value)
    if limit < 0:
        raise ValueError("max_entries must be nonnegative")
    return limit
