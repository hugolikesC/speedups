# Reuse the output after a reset

An unchanged page can appear at a new position with a different incoming
state. Look for a token whose **output and outgoing state** are independent
of its incoming state. From that token onward the same page will always
produce the same bytes and final state.

## Interface

Run `python3 -B check.py` from this directory using Python 3.10 or newer.
`cases(seed)` returns four complete workloads. Each function accepts
`(operation, setting, jobs)`. Each job is `(initial_state, pages)`, where
pages is an ordered tuple of bytes objects. Jobs are independent and
processed in order. The reply is a tuple of `(final_state, output_bytes)`
pairs, with one output byte per token. Empty jobs and pages are allowed.

Settings are integers from 1 through 255. The operations use these rules.

- **columns** places words of widths 1 through the line width, with a
  space between words. Wrap before an overflowing word. Emit its starting
  column, counting from zero. Token 0 forces a break, emits 255 and clears
  the occupied width. The initial width is between 0 and the setting.
- **stock** applies token minus 127 as a quantity change, clipping the
  balance to 0 through the bin capacity after each change. Token 255
  starts an empty bin. Emit the balance. The initial stock is in range.
- **dither** adds each nonzero gray level to the carried error. If the
  sum reaches the setting, subtract the setting and emit 255. Otherwise
  emit 0. A black pixel clears the error and emits 0 to prevent carry
  across a margin. Levels are at most the setting and the initial error
  is nonnegative and strictly smaller than the setting.

```python
from trial import direct, strong, optimized

page = bytes([3, 0, 2])
batch = ("columns", 8, ((0, (page,)), (4, (page,))))
expected = ((2, bytes([0, 255, 0])), (2, bytes([5, 255, 0])))
assert direct(batch) == strong(batch) == optimized(batch) == expected
```

The first word moves from column 0 to 5. Only its placement needs
recomputing. Both jobs share the break and the following word's placement.

## Methods and costs

`direct` scans every token. `strong` caches complete results by page
content and entry state. It ignores the state when the first token resets.
`optimized` also saves a template on first use of each page. It searches
for the first reset and keeps the input prefix, output suffix including
the reset, and exit state. For a new entry state it replays only that
prefix and appends the saved suffix. Without a reset it falls back to
full-page evaluation for a new state. Every method concatenates complete
output bytes. Caches last one call, with a fixed operation and setting.

For a page of length L with K distinct entry states and first reset at
index r, the optimized scan visits L + (K − 1)r tokens, plus one search
of at most L bytes. Complete-page memoization visits KL tokens unless
the page starts with a reset. There is an expected constant number of
dictionary operations per occurrence. Hashing and equality can cost O(L).
Allow O(L) template storage and O(KL) cached result bytes per distinct
page, plus keys, temporary slices and the complete returned output.
Copying rows and assembling final bytes still cost linear work.

The fourth workload uses short fresh image tiles without resets. Discovery
and storage add overhead with no work to reuse. A token that emits the
previous subtotal before clearing it also violates the reset condition
used here. The method requires pure transitions and no hidden context.
