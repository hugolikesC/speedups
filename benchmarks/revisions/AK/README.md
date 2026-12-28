# Counting TODO tags across source edits

`cases(seed)["todo-edits"]` returns `(scan, merge, documents)`. The 64 snapshots
start with a synthetic Python module of 1,024 scaling functions. Each of 21
rounds inserts a section, toggles a space and a colon in one new comment,
then deletes an adjacent old section of the same number of functions.
Insertion sites cycle through the front, tail and interior. Sections alternate
between 1–8 and 96–256 functions. A local seeded generator varies the code,
comments, section sizes, interior positions and direction of the toggle.

## Semantics

Count every literal, case-sensitive `b"TODO:"` in the raw bytes, including
inside strings or longer words. The summary is the count, first four bytes
and last four bytes. Short inputs keep all their bytes in each edge field.

```python
from workload import scan, merge, special

answer = merge(scan(b"xTO"), scan(b"DO:y"))
assert answer == (1, b"xTOD", b"DO:y")
counter = special(scan, merge)
assert counter.apply(b"xTODO y")[0] == 0
assert counter.apply(b"xTODO:y") == answer
```

The tag contains only one `T`, at its start. Matches cannot overlap, so
`bytes.count` is exact. Every match crossing a join fits in the left suffix
plus the right prefix. Neither edge alone can hold the tag. Adding the count
in this eight-byte-or-shorter string therefore counts each crossing once.
A scan costs O(n) time and a merge costs O(1) for this fixed tag.

## Specialist

`special(scan, merge)` uses the fixed tag directly. It retains one previous
snapshot and count. Exact byte comparisons extend disjoint common prefixes
and suffixes in successively halved steps down to a 1,024-byte granularity.
The ends need only be verified, even if more bytes match.

For a document of length L with verified ends of lengths p and s, recount
the half-open interval `[max(0, p-4), min(L, L-s+4))`. This includes every
match except those wholly within a verified end. Those excluded counts
are identical across revisions. Subtract the old window's count and add
the new one's, using each document's own length. Small snapshots, large
shrinks or insufficient common bytes trigger a full scan.

For old and new lengths m and n, the probes compare at most 4 min(m, n)
bytes by geometric summation. Reuse requires 2(p+s) > m, so both windows
together span at most n+16 bytes. An update takes O(n+1) worst-case time
and O(1) temporary space beyond the snapshots. Generating the workload
takes time and space linear in total snapshot bytes. The workload models
one editing pattern. The counter does no parsing or decoding, and the
count method relies on this tag's lack of self-overlap.

## Replay

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
The checks exercise seeds 1 and 2, arbitrary binary data, split and edit
boundaries, two interleaved counters and retained results. Success prints
`OK`.
