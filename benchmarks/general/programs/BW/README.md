# Recheck a successful rule on the next event from the same source

An interleaved stream can have little repetition globally while each
producer keeps working on the same job. A new order may still fit the same
machine, even if its exact requirements have changed.

Each call takes `(kind, rules, events)`. Rules and events are tuples.
An event is `(source_id, value)` with an integer source ID. All three
implementations return one Boolean per event, in input order. A match
means that at least one fixed rule accepts the current value.

| Kind | Input and acceptance condition | Strong control |
|---|---|---|
| `codes` | A parcel manifest contains a watched handling code as a complete field. | Split once and test disjointness with a frozen set. |
| `stations` | A machine capability mask contains all bits of the required mask. Both are unsigned integers of at most 256 bits. | Index machines by capability and intersect the corresponding machine bitsets. |
| `marks` | An 8 by 8 binary image differs from a reference in at most four pixels. Images and references are unsigned 64-bit integers. | Index five disjoint bit ranges. At least one must agree exactly. Verify candidates by counting different bits. |

Manifests are pipe-delimited bytes with both outer delimiters, such as
`b'|AB|CD|'`. Watched codes are nonempty bytes containing no pipes.

`direct` looks up manifest fields in a set or scans machines or marks until
a match. `optimized` stores the most recent successful rule per source.
It checks that rule first against the **current input**. For manifests the
probe includes both pipe boundaries. A failed or absent probe triggers a
full search, which also supplies the next successful rule. Failed searches
leave the previous candidate available. Only a verified match can bypass
the search. This reordering requires pure checks and a Boolean answer.
It would be invalid for reporting the first matching rule.

For example, source 7 first fits the machine with mask 3, then needs the
machine with mask 12, then requests a combination that neither provides.

```python
from trial import direct, strong, optimized

job = ('stations', (3, 12), ((7, 1), (2, 8), (7, 4), (7, 5)))
assert direct(job) == strong(job) == optimized(job) == (True, True, True, False)
```

With little source affinity the extra lookup and probe can lose work.
On the 48th unsuccessful probe or missing candidate within the first 64
events, the implementation switches to `strong` for the unanswered suffix.
The cutoff is a heuristic. A later shift can still incur repeated searches.
The fallback includes index construction, suffix slicing and output joining.

For m rules and g observed sources, the candidate table uses O(g) entries.
Manifest lookup also builds a set of m codes. A successful probe takes one
substring search or one bounded integer check. A full search scans the
manifest fields or up to m rules. The controls store up to five entries
per mark or 256 bitsets of m machine positions. All setup is local to a
call. Every implementation materializes the full output.

`cases(seed)` generates three jobs with occasional producer changes and
unusual events. The fourth job draws a fresh print reference at each event.
Run `python3 -B check.py` from this directory with Python 3.10 or newer.
The checks include both seeds, exact field boundaries, high mask bits,
four versus five pixel errors, changing matches and the fallback boundary.
