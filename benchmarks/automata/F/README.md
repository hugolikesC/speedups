# Full replay for byte scanners

`validate((initial, transitions, costs, edits))` checks one generated sample and returns a list of plain integer pairs. Entry zero is the initial answer. Entry `i + 1` is the complete answer after edit `i`. Each edit replaces the half-open byte range in the current document. Each scan starts again in state zero with score zero, even after an empty edit.

`reference(data, transitions, costs, state=0)` checks the tables and scans a single byte string from the given state. For each byte it adds the cost from the current state **before** following the transition. Python integers accumulate the score exactly. An empty string preserves the start state.

```python
from validate import reference

moves = ((1,) * 256, (0,) * 256)
costs = ((3,) * 256, (-2,) * 256)
assert reference(b"\x00\xff!", moves, costs) == (1, 4)
assert reference(b"", moves, costs, state=1) == (1, 0)
```

## Bounds

Both functions require plain built-in types and inspect every table entry, including unreachable cells. Each table is a tuple of 1–16 rows, each a tuple of 256 integers. Table heights must agree. Transition targets are zero-based state numbers. Costs range from −2³¹ to 2³¹ − 1 inclusive. Booleans and subclasses are excluded.

The standalone walker accepts byte strings up to 2³² bytes, subject to available memory. Generated samples have tighter limits. A plain list holds 56–104 tuples `(start, stop, data)` with plain integer offsets and a bytes payload. The list must include an insertion that only adds bytes, a deletion that only removes bytes and a replacement that does both. Every payload and document is at most 256 KiB. All versions together, including the initial document and repeats, must total 2,000,000–12,000,000 bytes inclusive. Case naming, variation across seeds and realism require separate review.

## Cost and checks

For `n` states, `E` edits and summed length `S`, validation takes O(256n + E + S) work. It checks both tables once, checks offsets against the evolving length, then rebuilds and walks every version. Extra space covers the output list and a constant number of document-sized buffers. Each standalone reference call takes O(256n + len(data)) work and constant extra space.

Run `python3 -B -bb check.py` with Python 3.10 or newer. The controls include a backward calculation for every start state, mutable byte edits with independently counted byte pairs, signed cost extremes, exact size limits and invalid inputs.
