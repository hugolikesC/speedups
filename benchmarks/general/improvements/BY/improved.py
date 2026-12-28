"""Reuse immutable row results after proving that the outputs agree."""

from operator import itemgetter


class _Requested(dict):
    """Convert a sparse catalog only at the IDs actually selected."""

    def __init__(self, records, convert):
        self.records = records
        self.convert = convert

    def __missing__(self, index):
        answer = self.convert(self.records[index])
        self[index] = answer
        return answer


def _constant_rows(value, batches):
    # With one possible output value, width alone specifies the exact reply.
    by_width = {0: ()}
    unit = (value,)
    output = []
    for row in batches:
        width = len(row)
        result = by_width.get(width)
        if result is None:
            result = by_width[width] = unit * width
        output.append(result)
    return tuple(output)


def improved(payload):
    tag, records, batches = payload
    if tag == "kits":
        convert = sum
    elif tag == "rgb":
        convert = bytes.hex
    elif tag == "notices":
        convert = " ".join
    else:
        raise ValueError(tag)

    size = len(records)
    if not size or not batches:
        return ((),) * len(batches)

    # Bound speculative conversions by batch count, even for very wide rows.
    dense = size <= 2 * len(batches)
    if dense:
        values = tuple(map(convert, records))
        first = values[0]
        if first == values[-1] and values.count(first) == size:
            return _constant_rows(first, batches)
        slots = [None] * size
    else:
        values = _Requested(records, convert)
        slots = {}

    output = []
    for row in batches:
        width = len(row)
        if width < 2:
            output.append((values[row[0]],) if width else ())
            continue

        # A shared second ID selects a candidate, never proof of a match.
        index = row[1]
        slot = slots[index] if dense else slots.get(index)
        possible = True
        if slot is not None and len(slot[0]) == width:
            source, reply, constant = slot
            if row is source or row == source:
                output.append(reply)
                continue
            # A different row of this width cannot also be all 'index'.
            possible = not constant

        if possible and row[0] == index == row[-1] and row.count(index) == width:
            reply = (values[index],) * width
            slots[index] = row, reply, True
        else:
            reply = itemgetter(*row)(values)
            slots[index] = row, reply, False
        output.append(reply)
    return tuple(output)
