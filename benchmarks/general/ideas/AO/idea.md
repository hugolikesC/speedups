# Packed record expansion with bounded page reuse

When byte codes select independent records, compile the 256 possible records
once. Join references to the table rows on a miss. On a verified repeat,
return the previous immutable output and skip even the per-code lookups.
Limit failed equality checks while allowing a second check immediately
after an isolated change.

## Contract

A request is a packed immutable `bytes` page of fixed length B ≥ 2. Each
byte selects a nonempty immutable byte string from a fixed, pure recipe
defined for every byte value. Return one contiguous `bytes` result per call,
concatenating the records in input order. Consumers must accept shared
results. Recipe changes require a new instance. Call sequentially.

```python
from experiment import Expand, Replay, decimal

rows = tuple(map(decimal, range(256)))
emit = Replay(Expand(rows.__getitem__), period=8)
assert emit(bytes((12, 0, 255))) == b"12,0,255,"
```

The applications are false-color RGB raster expansion, unsigned 8-bit
audio to signed little-endian 16-bit PCM, and decimal fields for a delimited
data export. The recipe can vary record lengths. Stateful codecs, mutable
buffers and callbacks with required side effects fall outside the contract.

## Online decision

Keep only the preceding input and result. At each call reduce positive debt
by one. Object identity always permits reuse. For distinct objects, expand
directly if debt exceeds the positive integer period q, or if a last-byte
test rejects the pair. Otherwise check full byte equality. Charge q units
of debt only for a failed full check. Every miss, including a skipped
check, installs the new pair. An equal fresh input replaces the old source
reference. No sample ever authorizes an answer.

Debt stays between 0 and 2q. In any L ≥ 1 consecutive calls, start just
after the first decrement. Each failure adds q and at most L−1 units can
drain. Thus failures F ≤ 2 + floor((L−1)/q), regardless of prior history.
A single failure from zero leaves the next check available. Two rapid
failures can suppress up to q−1 subsequent checks. A sustained run of
identical content gets a hit within q further calls of its first page.

## Evidence

Run `python3 -B experiment.py` with CPython 3.10+ in this directory.
Each trace has 128 pages of 256 bytes. The script compares every output
against direct per-code rendering, a compiled table alone, and the same
table with unrestricted adjacent reuse. It also checks every interval of
the traces at q = 1, 2, 3 and 8. The tables below use q = 8.

The switch trace has 24 fresh equal pages, 32 unrelated pages, 24 calls
with one shared object, 25 changing near-duplicates, then 23 fresh equal
pages. The bounded method assembles 66 pages and performs 16,896 table
lookups. The table alone assembles 128 and performs 32,768 lookups.
Direct rendering creates 32,768 row results. Each table method requires
256 at setup and none per item thereafter. The harness shares that table.

| Switch trace | Setup row bytes | Direct or table join bytes | Unrestricted join bytes | Bounded join bytes | Bounded margin vs table |
|---|---:|---:|---:|---:|---:|
| RGB | 768 | 98,304 | 46,080 | 50,688 | 88,422 |
| PCM | 512 | 65,536 | 30,720 | 33,792 | 56,678 |
| Decimal | 914 | 116,881 | 54,760 | 60,292 | 106,368 |

Join bytes count actual payload copied into newly assembled page results.
Direct rendering additionally produces that many bytes in separate row
results. Each compiled variant instead produces only the setup row bytes.
The consumer gets the same full content in all cases. Flattening all pages
afterward would add the same full output copy to each.

| Trace | Unrestricted joins / equality checks | Bounded joins | Identity / equal hits | Failed checks / last-byte vetoes / skips | Debt decrements |
|---|---:|---:|---:|---:|---:|
| Switch | 60 / 104 | 66 | 23 / 39 | 5 / 33 / 27 | 40 |
| Unrelated | 128 / 127 | 128 | 0 / 0 | 0 / 127 / 0 | 0 |
| Late difference | 128 / 127 | 128 | 0 / 0 | 17 / 0 / 110 | 126 |
| Blind interval | 18 / 127 | 128 | 0 / 0 | 17 / 0 / 110 | 126 |

## Costs and counterexamples

For H hits including E fresh equalities, G last-byte tests, and Y and W
join bytes for the table alone and bounded method, respectively, the
reported conservative payload margin is

`B H + 2(Y−W) − 2G − 2B(E+F)`.

This credits input codes skipped and one row read plus one output write
per avoided join byte. Each guard reads two bytes. Full equality is charged
both entire spans even if it stops early. This is application-level traffic
accounting. Python object overhead, allocator internals and physical memory
traffic are unmeasured. A positive margin covers the probe payload in this
model. Runtime also depends on dispatch, branch and reference costs.

Here each row is at least two bytes, so each hit saves at least 5B before
probe costs. In any L calls the extra payload versus the table alone is at
most `2L + 2B(2 + floor((L−1)/q))`. At L = 128 that gives 8,960 bytes
against at least 163,840 direct table payload accesses. Unrelated pages
with different final bytes cost 254 extra guard reads. Changing only the
penultimate byte costs at most 8,738 extra payload accesses in the trace.

Cache maintenance uses one page identity test per call, two reference stores
per assembled page, one per fresh hit, and constant scalar work. The
switch trace makes 171 such stores. Retained payload is the table plus
one input and output. Each join consumes B row references and may need
O(B) temporary references. A miss costs O(B + output length) after setup.
A fresh hit can cost O(B). An identity hit costs O(1).

The loss bound is relative to plain table expansion. In the blind trace
changes land exactly on eligible checks and repeats fall into cooldown.
Unrestricted reuse assembles only 18 pages. Skip replay for known unique
pages. For fewer than 256 total codes, direct rendering can avoid unused
table conversions. Already packed inputs are assumed. Any upstream packing
cost must be charged if that representation is unavailable.

This combines familiar lookup tables, string joining, single-entry
memoization and token-bucket rate limiting. The two-failure allowance and
the workload tradeoffs above are the design choices evaluated here.
