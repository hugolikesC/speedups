"""Packed record filters with a bounded fragmentation probe."""

from array import array
from itertools import compress


def _noisy(column, edge):
    # At most 512 adjacent decisions, independent of buffer length.
    size = min(len(column), 512)
    return size >= 64 and column.count(edge, 0, size) * 16 > size


def _mask(rgba, keep):
    # Four equal byte lanes per pixel. Fixed output length restores high zeros.
    lanes = bytearray(len(rgba))
    lanes[0::4] = lanes[1::4] = lanes[2::4] = lanes[3::4] = keep
    value = int.from_bytes(rgba, "little") & int.from_bytes(lanes, "little")
    return value.to_bytes(len(rgba), "little")


def _clear(data, keep):
    if _noisy(keep, b"\xff\x00"):
        if len(data) <= 65536:
            return _mask(data, keep)
        return b"".join(_mask(data[p:p+65536], keep[p//4:p//4+16384])
                        for p in range(0, len(data), 65536))

    find = keep.find
    i = find(0)
    if i < 0:
        return data
    out = bytearray(data)
    while i >= 0:
        j = find(255, i+1)
        if j < 0:
            out[4*i:] = bytearray(len(data) - 4*i)
            break
        out[4*i:4*j] = bytearray(4*(j-i))
        i = find(0, j+1)
    return bytes(out)


def _orders(data, take):
    if _noisy(take, b"\x00\x01") and array("Q").itemsize == 8:
        records = memoryview(data).cast("Q")
        return array("Q", compress(records, take)).tobytes()
    chunks = []
    add = chunks.append
    find = take.find
    i = find(1)
    while i >= 0:
        j = find(0, i+1)
        if j < 0:
            add(data[8*i:])
            break
        add(data[8*i:8*j])
        i = find(1, j+1)
    return b"".join(chunks)


def _cycles(data, take):
    result = []
    add = result.append
    find = take.find
    i = find(1)
    while i >= 0:
        j = find(0, i+1)
        if j < 0:
            add((i, len(take), sum(data[2*i+1::2])))
            break
        add((i, j, sum(data[2*i+1:2*j:2])))
        i = find(1, j+1)
    return tuple(result)


def competitor(payload):
    op, data, low, high = payload
    width = high - low + 1
    if op == "clear":
        keep = b"\xff"*low + bytes(width) + b"\xff"*(255-high)
        return _clear(data, data[3::4].translate(keep))
    select = bytes(low) + b"\x01"*width + bytes(255-high)
    if op == "orders":
        return _orders(data, data[4::8].translate(select))
    if op == "cycles":
        return _cycles(data, data[::2].translate(select))
    raise ValueError(op)
