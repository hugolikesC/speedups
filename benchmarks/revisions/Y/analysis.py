"""Exact snapshot statistics and callback counts for a single engine run."""


def _common(a, b, limit, *, suffix=False):
    """Find the common edge length, comparing only the unconfirmed interval."""
    matched = 0
    while matched < limit:
        probe = (matched + limit + 1) // 2
        if suffix:
            equal = (a[len(a) - probe:len(a) - matched] ==
                     b[len(b) - probe:len(b) - matched])
        else:
            equal = a[matched:probe] == b[matched:probe]
        if equal:
            matched = probe
        else:
            limit = probe - 1
    return matched


def describe(sample) -> dict[str, int]:
    """Describe a (scan, merge, documents) sample without invoking callbacks."""
    _, _, documents = sample
    total = duplicates = duplicate_bytes = 0
    unchanged = unchanged_bytes = prefix_bytes = suffix_bytes = 0
    smallest = len(documents[0]) if documents else 0
    largest = 0

    for i, data in enumerate(documents):
        size = len(data)
        total += size
        smallest = min(smallest, size)
        largest = max(largest, size)
        if i == 0:
            continue

        previous = documents[i - 1]
        same = data == previous
        # Find earlier occurrences in the short input list without storing
        # another history of documents or their hashes.
        if same or documents.index(data) < i:
            duplicates += 1
            duplicate_bytes += size
        if same:
            unchanged += 1
            unchanged_bytes += size
            prefix_bytes += size
            continue

        limit = min(len(previous), size)
        prefix = _common(previous, data, limit)
        prefix_bytes += prefix
        suffix_bytes += _common(previous, data, limit - prefix, suffix=True)

    return {
        "replies": len(documents),
        "total_bytes": total,
        "min_bytes": smallest,
        "max_bytes": largest,
        "duplicate_documents": duplicates,
        "duplicate_bytes": duplicate_bytes,
        "unchanged_documents": unchanged,
        "unchanged_bytes": unchanged_bytes,
        "prefix_bytes": prefix_bytes,
        "suffix_bytes": suffix_bytes,
    }


class _Scan:
    __slots__ = ("_scan", "calls", "nbytes")
    __hash__ = None

    def __init__(self, scan):
        self._scan = scan
        self.calls = self.nbytes = 0

    def __call__(self, data):
        self.calls += 1
        self.nbytes += len(data)
        return self._scan(data)


class _Merge:
    __slots__ = ("_merge", "calls")
    __hash__ = None

    def __init__(self, merge):
        self._merge = merge
        self.calls = 0

    def __call__(self, left, right):
        self.calls += 1
        return self._merge(left, right)


def account(make, sample) -> dict[str, int]:
    """Count setup and all applies. Peaks and skips cover applies only."""
    scan, merge, documents = sample
    counted_scan = _Scan(scan)
    counted_merge = _Merge(merge)
    engine = make(counted_scan, counted_merge)
    setup_scans = counted_scan.calls
    setup_bytes = counted_scan.nbytes
    setup_merges = counted_merge.calls

    replies = peak_scans = peak_bytes = peak_merges = 0
    scan_skips = merge_skips = callback_skips = zero_byte_replies = 0
    for data in documents:
        scans_before = counted_scan.calls
        bytes_before = counted_scan.nbytes
        merges_before = counted_merge.calls
        engine.apply(data)
        scans = counted_scan.calls - scans_before
        nbytes = counted_scan.nbytes - bytes_before
        merges = counted_merge.calls - merges_before
        replies += 1
        peak_scans = max(peak_scans, scans)
        peak_bytes = max(peak_bytes, nbytes)
        peak_merges = max(peak_merges, merges)
        scan_skips += scans == 0
        merge_skips += merges == 0
        callback_skips += scans == merges == 0
        zero_byte_replies += nbytes == 0

    return {
        "replies": replies,
        "scan_calls": counted_scan.calls,
        "scanned_bytes": counted_scan.nbytes,
        "merge_calls": counted_merge.calls,
        "setup_scan_calls": setup_scans,
        "setup_scanned_bytes": setup_bytes,
        "setup_merge_calls": setup_merges,
        "peak_scan_calls": peak_scans,
        "peak_scanned_bytes": peak_bytes,
        "peak_merge_calls": peak_merges,
        "scan_skips": scan_skips,
        "merge_skips": merge_skips,
        "callback_skips": callback_skips,
        "zero_byte_replies": zero_byte_replies,
    }
