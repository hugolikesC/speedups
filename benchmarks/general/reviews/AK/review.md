# Review of cycle jumps in deterministic byte loops

**Verdict — a niche optimization with a useful composition rule.** Jumps
can eliminate nearly all ordinary loop iterations on periodic input, provided
the control returns soon enough. An extra palette bank took the same 8,192
input bytes from 32 ordinary iterations to 8,192. Even when jumps succeed,
a compact transition table can need fewer underlying step evaluations.

## Independent transfer

The new application expands indexed raster data. Byte 255 advances a palette
bank without drawing. Other bytes emit three RGB bytes and contribute red
minus blue to a signed total. Every method must return the final bank, total
and all RGB bytes in order. All start cold. The direct loop visits and
evaluates each byte once.

**Last** keeps the most recent incoming control and step result for each
byte, requiring only control equality. **Indexed** has a slot per
`(bank, byte)`, possible here because banks are small dense integers.
**Both** adds Last only to the steps actually visited by Jump. The table
counts underlying step evaluations. Jump's column also gives the number of
ordinary visits for Both. Last and standalone Indexed visit all N bytes.

| Case | N / output bytes | Jump | Last | Both | Indexed |
|---|---:|---:|---:|---:|---:|
| Random 64-color texture | 8,192 / 24,576 | 8,192 | 64 | 64 | 64 |
| Alternating command and pixel, two banks | 8,192 / 12,288 | 8 | 8,192 | 8 | 4 |
| Two-bank pattern then texture | 16,384 / 36,864 | 8,200 | 8,255 | 71 | 67 |
| Same pattern, eight banks | 8,192 / 12,288 | 32 | 8,192 | 32 | 16 |
| Same pattern, nine banks | 8,192 / 12,288 | 8,192 | 8,192 | 8,192 | 18 |
| Repeated 64-pixel ramp and command | 8,320 / 24,576 | 8,320 | 8,320 | 8,320 | 130 |
| Twelve distinct pixels | 12 / 36 | 12 | 12 | 12 | 12 |

For alternating command and pixel, the inferred stride is two bytes. The
control advances one bank per stride. The longest tested distance from a
checkpoint is eight strides, so **every bank count above eight** defeats
this search. With nine banks the method pays for eight successful seed
searches, 128 control comparisons, 40 saves and 136 walk entries without
skipping a byte. In the ramp family, 16 to 255 distinct pixels followed by
one command give a period above 16. With two banks the incoming control
alternates at each occurrence of every byte. Both methods miss every time.

## Why combine them

Use pure total steps, immutable controls and results, and pure, total boolean
equality forming an equivalence relation. Equal controls must yield equal
deltas, identical fragments and equivalent successor controls on each byte.
Only the final triple is observable. Each Last hit substitutes exactly that
transition, so the jump decisions, ordinary visits and replay remain valid.

For each byte separately, write down the incoming control classes in visit
order. Last pays one step per run of equal classes. Jump executes a
subsequence of the original transitions because each omitted cycle is a
verified copy. Deleting entries cannot increase a sequence's run count.
Consequently **Both evaluates at most the smaller of the Jump and Last
counts**, with no prediction or extra learning pass. This argument also
applies to other order-preserving shortcuts that only omit transitions.

With dense controls, Indexed evaluates each distinct pair once. A skipped
cycle contains only pairs seen in its observed copy. Thus jumping inside
Indexed leaves the number of distinct pairs unchanged while removing
lookups and per-byte loop work. The program checks this on all seven rasters.

## Work beyond step evaluations

* Each ordinary visit adds a delta and extends the output once, even on a
  table hit. Last initializes and clears 256 slots. For V visits, F filled slots and
  C evaluations it makes V lookups, V−F control comparisons, C stores
  including C−F replacements, and releases F live entries. Each stores
  references to the incoming control and complete transition. There is no
  cross-call cache. Retained objects may themselves be large. Indexed
  initializes and clears 256 slots per bank, computes
  one index and probes per visit, and writes one slot per distinct pair.
* On the mixed input, Last alone makes 16,384 probes and 16,319 comparisons.
  Both makes 8,200 probes, 8,135 comparisons and 71 stores, including six
  replacements. It peaks at 65 occupied slots and 192 logical fragment bytes.
  Two-bank Indexed uses 512 slots and holds 195 fragment bytes in 67 entries.
* In that same case Jump and Both each make 36 walk entries and 32 seed
  probes (512 seed bytes, at most 31 search bytes per probe). One hit costs
  two checkpoints and three control tests. One jump uses 23 prefix tests
  spanning at most 9,208 bytes, 3,064 pattern bytes and one update of the
  total by multiplication. The drivers append 24,588 ordinary bytes and
  replay 12,276 in two writes with 12,282 scratch bytes. Every method
  materializes and freezes all 36,864 bytes. The script prints these work
  categories for each input. Input construction, instrumentation, allocator
  costs and validation are outside the comparison.

Adding Last to Jump on the mixed case is worthwhile only if the saved
8,129 step evaluations cover the extra table and equality work. On the
ramp it incurs 8,320 probes, 8,255 comparisons and 8,320 stores for zero
savings. Prefer direct evaluation for short inputs or expensive equality.
A compact known state space favors testing Indexed first. These are
operation counts without a time guarantee.

## Contract edge and replay

The full-output checks passed for 184 inputs, including all 16 two-state
binary tables with unhashable controls and boundary edits. They rechecked
552 saved replies after later calls and tested all 32,768 deletions of
five-element traces over two bytes and two controls.

One separate probe exposed an equality precondition. On 256 zero bytes
with two independently built immutable 1,500-link controls and a constant
step, the direct loop completed. Jump raised `RecursionError` comparing
the controls on this interpreter. The exact depth limit can vary. Require
total comparison explicitly, or bypass jumping for such values.

Run `python3 -B independent.py` for the standalone baselines. To compare
the original driver, put its directory on `PYTHONPATH` and run
`python3 -B independent.py --compare`. The added mechanisms use ordinary
transition memoization and direct addressing. The run-count argument
explains when they combine safely with verified skipping.
