"""Build nondecreasing runs of row intervals, then slice their answers once."""


def _order(line):
    code, units, cents, basis_points = map(int, line.split())
    amount = units * cents
    rebate = (basis_points * amount + 5000) // 10000
    return code, amount, rebate, amount - rebate


def _geometry(line):
    fields = tuple(map(int, line.split()))
    x, y = fields[1::2], fields[2::2]
    return fields[0], min(x), min(y), max(x), max(y)


def _search(line):
    key, _, words = line.partition(b" ")
    return key, tuple(sorted(set(words.lower().split())))


def _runs(snapshots):
    """Each interval names rows in the concatenation of nonoverlapping tails."""
    rows, intervals = [], []
    old = b""
    begin = 0
    for data in snapshots:
        if data == old:
            intervals.append((begin, len(rows)))
            continue
        if not data:
            begin = len(rows)
        elif not old:
            rows.extend(data.splitlines())
        elif old[-1] == 10 and data.startswith(old):
            rows.extend(data[len(old):].splitlines())
        else:
            # Look near the front for a substantial slide. Only the full
            # boundary-aligned byte comparison authorizes sharing any records.
            shared = 0
            if old[-1] == 10:
                probe = data[:24]
                cut = old.find(probe, 1, len(old) // 2 + len(probe))
                if cut > 0 and old[cut - 1] == 10:
                    size = len(old) - cut
                    if size <= len(data) and data.startswith(memoryview(old)[cut:]):
                        shared = size
                        begin += old.count(b"\n", 0, cut)
            if shared:
                rows.extend(data[shared:].splitlines())
            else:
                yield rows, intervals
                rows, intervals = data.splitlines(), []
                begin = 0
        old = data
        intervals.append((begin, len(rows)))
    if intervals:
        yield rows, intervals


class _Index(dict):
    """Exact row reuse after a discontinuity. Created only on demand."""

    def __missing__(self, line):
        result = self.decode(line)
        self[line] = result
        return result


def competitor(payload):
    operation, snapshots = payload
    if operation == "orders":
        decode = _order
    elif operation == "geometry":
        decode = _geometry
    elif operation == "search":
        decode = _search
    else:
        raise ValueError(operation)

    answers = []
    lookup = None
    for rows, intervals in _runs(snapshots):
        if lookup is None:
            values = tuple(map(decode, rows))
            if len(intervals) < len(snapshots):
                table = _Index(zip(rows, values))
                table.decode = decode
                lookup = table.__getitem__
        else:
            values = tuple(map(lookup, rows))

        if len(intervals) == 1:
            answers.append(values)
        else:
            last = None
            for interval in intervals:
                if interval != last:
                    left, right = interval
                    result = values[left:right]
                    last = interval
                answers.append(result)
    return tuple(answers)
