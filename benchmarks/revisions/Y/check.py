"""Small deterministic checks for analysis.py."""

from analysis import account, describe


def _reference(documents):
    lengths = list(map(len, documents))
    repeats = [d for i, d in enumerate(documents) if d in documents[:i]]
    unchanged = []
    prefix = suffix = 0
    for a, b in zip(documents, documents[1:]):
        if a == b:
            unchanged.append(b)
        while a and b and a[0] == b[0]:
            prefix += 1
            a, b = a[1:], b[1:]
        while a and b and a[-1] == b[-1]:
            suffix += 1
            a, b = a[:-1], b[:-1]
    return {
        "replies": len(documents),
        "total_bytes": sum(lengths),
        "min_bytes": min(lengths, default=0),
        "max_bytes": max(lengths, default=0),
        "duplicate_documents": len(repeats),
        "duplicate_bytes": sum(map(len, repeats)),
        "unchanged_documents": len(unchanged),
        "unchanged_bytes": sum(map(len, unchanged)),
        "prefix_bytes": prefix,
        "suffix_bytes": suffix,
    }


def _check_descriptions():
    def unused(*args):
        raise AssertionError("describe called a callback")

    words = [b""]
    for size in range(1, 5):
        words.extend(bytes((bits >> i) & 1 for i in range(size))
                     for bits in range(1 << size))
    for a in words:
        for b in words:
            docs = [a, b]
            assert describe((unused, unused, docs)) == _reference(docs)

    mixed = [b"aba", b"abba", b"aba", b"", b"", b"aaa", b"aaaa", b"aaa"]
    first = describe((unused, unused, mixed))
    for docs in ([], [b""], [bytes(range(256))], words + words[::-1]):
        assert describe((unused, unused, docs)) == _reference(docs)
    assert first == _reference(mixed)


class _Concat:
    """Unhashable test callback using None for the empty summary."""
    __hash__ = None

    def __call__(self, *parts):
        return b"".join(part or b"" for part in parts) or None


class _Probe:
    def __init__(self, scan, merge):
        for callback in (scan, merge):
            try:
                hash(callback)
            except TypeError:
                pass
            else:
                raise AssertionError("expected an unhashable wrapper")
        self.scan, self.merge = scan, merge
        self.left, self.right = scan(b"first"), scan(b"end")
        self.both = merge(self.left, self.right)
        self.previous = None

    def apply(self, data):
        if data == self.previous:
            return self.last
        if data == b"firstend":
            result = self.both
        elif data == b"endfirst":
            result = self.merge(self.right, self.left)
        elif not data:
            result = self.scan(data)
        else:
            result = self.merge(self.scan(data[:1]), self.scan(data[1:]))
        self.previous, self.last = data, result
        return result


def _check_accounting():
    replies = []

    class RecordingProbe(_Probe):
        def apply(self, data):
            answer = super().apply(data)
            replies.append(answer)
            return answer

    docs = [b"firstend", b"endfirst", b"endfirst", b"", b"", b"\xff\0x"]
    sample = (_Concat(), _Concat(), docs)
    expected = {
        "replies": 6,
        "scan_calls": 5, "scanned_bytes": 11, "merge_calls": 3,
        "setup_scan_calls": 2, "setup_scanned_bytes": 8, "setup_merge_calls": 1,
        "peak_scan_calls": 2, "peak_scanned_bytes": 3, "peak_merge_calls": 1,
        "scan_skips": 4, "merge_skips": 4, "callback_skips": 3,
        "zero_byte_replies": 5,
    }
    saved = account(RecordingProbe, sample)
    assert saved == expected
    assert all(type(value) is int for value in saved.values())

    empty = account(_Probe, (bytes, bytes.__add__, []))
    for name in ("scan_calls", "scanned_bytes", "merge_calls"):
        assert empty[name] == empty["setup_" + name] == expected["setup_" + name]
    assert all(empty[k] == 0 for k in expected if not k.startswith("setup_")
               and k not in ("scan_calls", "scanned_bytes", "merge_calls"))

    assert account(_Probe, sample) == expected
    assert saved == expected
    assert replies == [sample[0](d) for d in docs]


def _check_split_scans():
    class Split:
        def __init__(self, scan, merge):
            self.scan, self.merge = scan, merge

        def apply(self, data):
            result = self.scan(b"")
            for i in range(0, len(data), 3):
                result = self.merge(result, self.scan(data[i:i + 3]))
            return result

    for size in range(32):
        docs = [bytes(i) for i in range(size + 1)]
        chunks = [(len(d) + 2) // 3 for d in docs]
        counts = account(Split, (bytes, bytes.__add__, docs))
        assert counts == {
            "replies": len(docs),
            "scan_calls": len(docs) + sum(chunks),
            "scanned_bytes": sum(map(len, docs)),
            "merge_calls": sum(chunks),
            "setup_scan_calls": 0, "setup_scanned_bytes": 0, "setup_merge_calls": 0,
            "peak_scan_calls": 1 + max(chunks), "peak_scanned_bytes": size,
            "peak_merge_calls": max(chunks),
            "scan_skips": 0, "merge_skips": 1, "callback_skips": 0,
            "zero_byte_replies": 1,
        }


if __name__ == "__main__":
    _check_descriptions()
    _check_accounting()
    _check_split_scans()
    print("checks passed")
