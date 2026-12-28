"""Layout-specific byte gathering with sparse repairs for nearly affine indices."""

from itertools import chain, compress, islice
from operator import itemgetter, ne
from struct import Struct


def _records(data, width):
    count = len(data) // width
    return memoryview(data)[:count * width].cast("B", (count, width))


def _streams(width, stations, data):
    if stations == 1:
        return (data,)
    if not data:
        return (b"",) * stations
    if width == 1:
        return tuple(data[j::stations] for j in range(stations))
    grid = _records(data, width)
    return tuple(grid[j::stations].tobytes() for j in range(stations))


def _glyphs(width, height, cols, ids, data):
    if not ids or not height:
        return (b"",) * len(ids)
    size = width * height
    if cols == 1:
        return tuple(data[i * size:(i + 1) * size] for i in ids)
    grid = _records(data, width)
    blocks, extra = divmod(len(data), cols * size)
    if not extra and 4 * len(ids) >= 3 * blocks * cols and blocks > 1:
        # Dense subset. Gather a whole column once, then split into glyphs.
        split = Struct("=" + f"{size}s" * blocks).unpack
        columns = [split(grid[j::cols].tobytes()) for j in range(cols)]
        tiles = tuple(chain.from_iterable(zip(*columns)))
        return tuple(map(tiles.__getitem__, ids))
    out = []
    span = height * cols
    for i in ids:
        band, column = divmod(i, cols)
        first = band * span + column
        out.append(grid[first:first + span:cols].tobytes())
    return tuple(out)


def _rings(width, pivot, banks):
    if not banks or not banks[0]:
        return (b"",) * len(banks)
    if not pivot or pivot * width == len(banks[0]):
        if width == 1:
            return tuple(bank[::-1] for bank in banks)
        return tuple(_records(bank, width)[::-1].tobytes() for bank in banks)
    edge = pivot - 1
    if width == 1:
        return tuple(bank[edge::-1] + bank[:edge:-1] for bank in banks)
    result = []
    for bank in banks:
        grid = _records(bank, width)
        result.append(grid[edge::-1].tobytes() + grid[:edge:-1].tobytes())
    return tuple(result)


def _mesh(width, pitch, ids, frames):
    n = len(ids)
    if not frames or not n:
        return (b"",) * len(frames)
    first = ids[0]
    if n == 1 or not pitch:
        pos = first * pitch
        return tuple(f[pos:pos + width] * n for f in frames)

    # Predict an arithmetic progression, verifying every retained prediction.
    # Stop testing a poor fit after one exception per 32 positions.
    step = ids[1] - first
    last = first + (n - 1) * step
    if n >= 4 and last >= 0 and pitch % width == 0:
        if not step:
            if ids.count(first) == n:
                pos = first * pitch
                return tuple(f[pos:pos + width] * n for f in frames)
        elif all(max(first, last) * pitch + width <= len(f) for f in frames):
            budget = n // 32
            predicted = range(first, last + step, step)
            differs = compress(range(n), map(ne, ids, predicted))
            bad = tuple(islice(differs, budget + 1))
            if len(bad) <= budget:
                patches = [(slice(j * width, (j + 1) * width),
                            slice(ids[j] * pitch, ids[j] * pitch + width))
                           for j in bad]
                scale = pitch // width
                stop = (last + step) * scale
                take = slice(first * scale, stop if stop >= 0 else None, step * scale)
                output = []
                for frame in frames:
                    rows = _records(frame, width)[take]
                    if patches:
                        packed = bytearray(rows)
                        for dest, source in patches:
                            packed[dest] = frame[source]
                        output.append(bytes(packed))
                    else:
                        output.append(rows.tobytes())
                return tuple(output)

    # Dense irregular indices can reuse a packed table of source fields.
    count = max(ids) + 1
    if pitch >= width and count <= 2 * n:
        field = f"{width}s"
        skip = f"{pitch - width}x" if pitch > width else ""
        unpack = Struct("=" + (field + skip) * (count - 1) + field).unpack_from
        select = itemgetter(*ids)
        return tuple(b"".join(select(unpack(frame))) for frame in frames)
    offsets = tuple(i * pitch for i in ids)
    return tuple(b"".join([frame[o:o + width] for o in offsets]) for frame in frames)


def competitor(payload):
    kind = payload[0]
    if kind == "streams":
        return _streams(*payload[1:])
    if kind == "glyphs":
        return _glyphs(*payload[1:])
    if kind == "rings":
        return _rings(*payload[1:])
    if kind == "mesh":
        return _mesh(*payload[1:])
    raise ValueError("unknown layout")
