"""Job-local catalog lookup with one reusable constant row per requested ID."""

from collections import defaultdict
from operator import itemgetter


class _Requested(dict):
    def __init__(self, records, convert):
        super().__init__()
        self.records = records
        self.convert = convert

    def __missing__(self, index):
        value = self.convert(self.records[index])
        self[index] = value
        return value


def competitor(payload):
    tag, records, batches = payload
    if tag == "kits":
        convert = sum
    elif tag == "rgb":
        convert = bytes.hex
    elif tag == "notices":
        convert = " ".join
    else:
        raise ValueError(tag)

    # Even all-distinct positions could not consume a larger catalog.
    if len(records) > sum(map(len, batches)):
        values = _Requested(records, convert)
        runs = defaultdict(tuple)
    else:
        values = tuple(map(convert, records))
        runs = [()] * len(records)

    output = []
    for row in batches:
        width = len(row)
        if not width:
            output.append(())
            continue
        index = row[0]
        # Short-range change rejects texture, long-range change rejects blocks.
        if width > 1 and (row[1] != index or row[width // 2] != index
                          or row.count(index) != width):
            output.append(itemgetter(*row)(values))
            continue
        block = runs[index]
        if len(block) != width:
            block = runs[index] = (values[index],) * width
        output.append(block)
    return tuple(output)
