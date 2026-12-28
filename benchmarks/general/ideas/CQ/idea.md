# Reuse before slicing

A common inner loop applies a pure function to byte ranges. Putting an LRU
on the function still builds each argument. Move the point of reuse ahead
of the slice and let the spans themselves supply the key material.

```python
from experiment import reuse

count = reuse(lambda b: b.count(b"oak"))
source = b"oak " * 40
assert count(source, [(0, 80), (80, 160), (0, 80), (9, 9)]) == [20, 20, 20, 0]
```

Create `run = reuse(fn)` once. Replace
`[fn(buf[l:r]) for l, r in spans]` with `run(buf, spans)`. No key extractor,
schema, reuse forecast or changes to the callback are needed. The caller
already has boundaries. Discovering them, for example by parsing an entire
document first, is outside the savings.

## Contract and invariant

Use exact immutable `bytes`, half-open spans with built-in integers
such that `0 <= l <= r <= len(buf)`,
and sequential calls without reentry. The callback must be total on the
input domain, depend only on the bytes and return bounded immutable values
safe to share. Outputs are lists in input order, with duplicates. Identity,
side effects, mutations, changing configuration and callbacks whose effects
depend on call count are outside the contract. Create a fresh wrapper if a
fixed setting changes.

A cache entry stores its exact slice, result and a location hint consisting
of a fresh per-call object and a left offset. Length is part of every tag.
An equal token and offset prove equality in the same immutable buffer. For
any other location, `buf.startswith(key, l, r)` plus equal lengths proves
equality without a slice. Only a confirmed match updates the hint. The token
does not reference the input buffer. A full-buffer slice can be retained as
a key only within the length limit. Every miss or bypass executes the
original operation. These facts prove correctness by induction even when
all samples collide and when hints outlive the buffer.

## Policy

* Bypass lengths outside 64–8,192. After 16 consecutive eligible probe
  misses, run the next 64 eligible spans directly. Preserve existing entries
  and carry this state between calls.
* Form a tag from length and two little-endian 8-byte words read in place
  near the thirds. For length n, the initial offsets are q = floor((n−8)/3)
  and n−8−q. Both take the same shift from {0, 8, 16}, so q ≥ 18 keeps
  them in bounds. The tag locates candidates only.
* Probe a protected LRU first and a probationary FIFO second. Each holds
  31 tags. A cold result enters probation with the slice already built for
  its callback. A second exact use promotes it. Each insertion replaces
  any identical tag in its destination bank or evicts the oldest entry if
  full. A scan of one-use items cannot evict a protected entry directly.
* On a miss with at least one rejected candidate, rotate the shift for
  `n % 64` by 8 modulo 24 for future probes. This tries different columns
  when the current words repeatedly cover shared syntax. Keep the current
  insertion under its original tag. No sweep is needed. Old hits can be
  lost, including for unrelated lengths in the same shift bin. Exact
  confirmation still applies. Set `rotate=False` to isolate this choice.

## Accounting

One compiled word reader is shared. Each cold wrapper starts two empty
ordered dictionaries and 64 shift cells. Each batch makes one token and
one output list. All paths visit N spans and produce N outputs. Reuse
adds N length gates. Each of P active probes reads 16 sample bytes, creates
two short unpack results and a three-integer tag, reads one shift cell and
does one or two dictionary lookups. Dictionary operations still hash small
tags. No full payload is hashed by this layer. A position hit skips the
content check. Other candidates cost up to their length in equality work.
Successful content checks write two hint fields.

With I installs, T promotions and H total hits there are I+T destination
pops by tag and I+T assignments, T trial deletions, H−T LRU refreshes and
`oldest` additional front removals. Evictions include same-tag replacement.
Each rotation writes one shift cell. The executable meters these events
or prints their operands. Counters are optional. For results bounded by
C bytes each, live payload is at most 62 × (8,192 + C) bytes plus
metadata and transient locals. This excludes the input, output and
callback workspace. Dictionary operations have expected constant cost
and the bank size bounds collision chains.

For a direct loop, let F be each avoided callback cost and S the cost of
its slice. Break-even requires the sum of F+S on hits to exceed setup,
gates, sample loads, tag creation and hashing, exact checks, hint writes,
evictions and all other bookkeeping. A slice LRU already avoids some F.
Against it, charge any extra callbacks due to conflicts or pauses, and
credit saved slice construction and full-key hashing. Repeated positions
alone favor the simpler coordinate LRU. A cheap view-aware callback can
also avoid slicing directly. No time ratio follows from these counts.

## Reproduction and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` here with Python
3.10+. The demonstration builds synthetic buffers and spans once, then
compares complete ordered results from cold starts. Slice LRU uses one
62-entry `functools.lru_cache` keyed by sliced bytes. Span LRU builds a
62-entry cache of integer endpoint pairs per buffer. Both probe N times
and install on every callback miss. They cap entry count only. Each
output row gives callback calls and bytes delivered to those calls.
All positive-length demonstration slices are proper and longer than one
byte. Direct and slice LRU prepare the entire direct byte column. Slice
LRU submits those same bytes as keys, including on hits. Span LRU and
reuse prepare only their callback bytes. These are logical byte volumes,
independent of machine-level copy or hashing details.

| Case | Direct calls / bytes | Slice LRU calls | Span LRU calls | Reuse calls / bytes | Sample bytes | Exact checks / byte upper bound |
|---|---:|---:|---:|---:|---:|---:|
| Paragraph layout | 168 / 77,092 | 30 | 168 | 30 / 15,429 | 2,688 | 138 / 61,663 |
| Signal energy | 240 / 245,760 | 12 | 12 | 12 / 12,288 | 3,840 | 0 / 0 |
| Packing mass | 320 / 142,816 | 288 | 320 | 265 / 118,384 | 5,120 | 57 / 25,312 |

Layout wraps six shared paragraphs and one new note in each of 24 buffers.
The 138 content hits still require equality checks. Signal analysis revisits
12 positions in a single bank, avoiding 228 scans of 512 signed samples.
The coordinate LRU ties it on callback and slice counts with fewer moving
parts. In 32 packing lists a stock JSON recipe appears twice among eight
one-offs. Its next list is eight lists away. Two rotations reduced candidate
checks from 572 to 57 and recipe parses from 288 to 265 compared with
fixed samples on these same 320 spans. Peak retained key bytes rose from
5,344 to 17,854. The rotating policy was developed after seeing collisions
in this synthetic format. Its benefit on unseen data remains untested.

## When to decline

* A one-pass stream made 256/256 callbacks and paid for 64 probes despite
  skipping 192. A 63-item cycle missed 252/252 times. Known scans should
  go directly to the callback.
* Four spans differing only at the final byte defeat every sample shift.
  Reuse made 241/242 calls versus 4/242 for slice LRU, with 95 full-range
  checks charged up to 48,640 bytes. Use full keys for such layouts.
* Sixteen unique misses immediately before 64 repeats caused 80/80 calls
  versus 17/80 for either LRU. Length gating likewise missed 48/48 versus
  4/48. Both safeguards can lose useful work.
* Reading just the first byte of each of 64 equal regions produced 63 hits
  and submitted 32,256 bytes for equality checks. Reading directly by offset
  takes only 64 single-byte accesses.

## Background

The ingredients come from ordinary memoization, loop-invariant code motion,
sampled candidate filtering followed by exact comparison, locality hints
and segmented caches. The probation and protected distinction resembles
SLRU and 2Q. This version stores the value immediately in probation and
keeps no ghost history. The experiment asks what happens when these choices
are made before materializing an argument. No novelty claim is intended.
