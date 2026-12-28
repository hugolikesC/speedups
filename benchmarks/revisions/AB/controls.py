"""Whole-document and fixed-offset controls for byte snapshots."""

_BLOCK_SIZE = 4096


class Whole:
    """Scan every snapshot in a single call."""

    __slots__ = ("_scan",)

    def __init__(self, scan, merge):
        self._scan = scan

    def apply(self, data):
        return self._scan(data)


class Positional:
    """Reuse a block's summary only at the same offset in the last snapshot."""

    __slots__ = ("_scan", "_merge", "_blocks")

    def __init__(self, scan, merge):
        self._scan = scan
        self._merge = merge
        self._blocks = []

    def apply(self, data):
        previous = self._blocks
        blocks = []
        for index, start in enumerate(range(0, len(data), _BLOCK_SIZE)):
            block = data[start:start + _BLOCK_SIZE]
            if index < len(previous) and previous[index][0] == block:
                entry = previous[index]
            else:
                entry = (block, self._scan(block))
            blocks.append(entry)

        self._blocks = blocks
        if not blocks:
            return self._scan(data)
        result = blocks[0][1]
        for index in range(1, len(blocks)):
            result = self._merge(result, blocks[index][1])
        return result
