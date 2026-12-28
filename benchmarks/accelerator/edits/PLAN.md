# Whole-stream comparison for ordered edits

## Question and scope

Can one ordered reduction API save work across ordinary changes, including
cases where a short handwritten solution is available? Fix seven synthetic
applications and two seeds per application, 649103 and 1297843. There is no
algorithm selection or claim of independent held-out data.

One delivery interface supplies complete immutable tuples. The other supplies
the initial tuple and then atomic batches of sequential, current-offset item
replacements. Both require exactly the same ordered results, including the
initial answer. Input generation, finding edits and converting between these
interfaces are upstream tasks. **Compare methods only within an interface.**
A user starting with snapshots cannot assume access to the splice timings
without also paying to discover edits.

## Applications

| Name | Initial records | Changes | Answer and revision pattern |
|---|---:|---:|---|
| invoice | 8,192 | 64 | Exact cents across quantity and price lines. Correct a few lines, append postings and remove earlier entries. |
| receipts | 672 | 42 | Parse JSON receipts and total each after discount and rounded tax. Amend a few receipts at a time. |
| balance | 16,384 | 62 | Net account change and lowest running balance, including the opening zero. Replace equal-size spans up to half the ledger. |
| robot | 4,096 | 52 | Final grid coordinates and heading after move and turn commands. Edit mostly near the tail and occasionally at the start. |
| monitor | 12,288 | 60 | Window size, leading, trailing and longest runs of failed samples. Drop old samples, append new ones and patch outages. |
| manifest | 1,536 | 46 | Complete newline-delimited JSON output as bytes. Include variable-size and wide replacements. |
| peak | 6,144 | 32 | Highest nonnegative reading, with −1 for no data. Replace half, three quarters or all readings on routine refreshes. |

The generator in [scenarios.py](scenarios.py) fixes every change and its
order. All applications include undo and unchanged frames. Monitor,
manifest and peak include a clear followed by restoration. The ordinary
and adverse patterns have equal status. The balance, path, outage and
rendering summaries depend on order. Full rendering also makes the cost
of materializing a large answer unavoidable.

## Competing methods

**Snapshots** uses `Accelerator().edits(project, merge, identity)` with
`apply` on every tuple. The snapshot controls are the following.

* **Full** recomputes the result directly with a task-specific function.
  It uses arithmetic loops and built-ins, including `sum`, `max`, byte
  splitting and byte joining. There is no generic index or validation tax.
* **MemoFull** gives each stream a fresh `functools.lru_cache(maxsize=4096)`
  around the projection. It reduces the whole sequence every time. It uses
  built-in sum, maximum or byte joining where applicable. Each application
  has a single item type and fixed item schema, so ordinary cache key equality
  is sufficient.

**Edits** uses the same default API on the initial tuple, then `edit` for
one replacement and `batch` for multiple or zero replacements. Only the
current update is applied. Its controls are the following.

* **Blocks** keeps the current projections in blocks of 32 to 64 items,
  except for a smaller sole block. A splice projects only incoming records,
  updates the affected block summaries, repairs short blocks and updates
  cumulative lengths. It combines the block summaries once per changed
  frame. This is a separate editor with binary search and flat block lists.
* **Specialist** uses a separate practical method for each task. Invoices
  and receipts store their prior line charges and adjust by subtraction and
  addition. Balance maintains a fixed-size array segment tree with a sum
  and minimum per node. Robot stores path checkpoints and revisits only
  the suffix from the earliest edit. Monitor patches a bytearray and uses
  built-in splitting. Manifest patches already formatted lines and joins
  the current lines. Peak replaces whole tuples where possible and calls
  the built-in maximum. See [controls.py](controls.py).

All six methods are fixed in advance. The two API arms use the same three
frozen production files and their default settings. Specialists can exploit
their particular problem and valid input domains. The balance specialist
requires the fixed widths of its stream. No competitor sees the oracle,
future changes or another method's outputs.

## Clocks

Run on one machine, one ordinary GIL CPython process at a time, versions
3.13 and 3.15 with `PYTHONHASHSEED=280173` and automatic collection enabled.
Prepare the immutable inputs and reference answers before timing. Reuse the
same input objects across passes. Exclude imports and source checks. Include
creation of the fresh stream, all application-specific setup, projection
caches, index construction, every delivered answer and release of the
stream state. Read the first timestamp after retaining the initial answer.
Stop after exhausting and releasing the generator with all outputs alive.
Check the complete list and exact result types outside the clock on every
pass. Generation zero is collected before each timed call. Interpreter,
allocator and object-hash caches can be warm. No loop overhead is subtracted.

Order the 14 jobs by the digest of the application and seed. Give every
method one excluded warmup. For each job, relabel six methods by the SHA-256
digest of the job key and method. Rotate the offsets 0, 1, −1, 2, −2, 3
modulo six. Order those six rows deterministically by their job-specific
digest. Each method occupies each position once and each ordered neighbor
pair occurs once within scored rows. Each measurement stores total and
setup-through-first nanoseconds. The warmup is entry zero.

The complete stream is primary. Compute twice each median as the sum of
the third and fourth sorted scored durations. Within each input format,
compare the API to both controls and to the faster control per stream and
metric chosen in hindsight. Report unrounded strict wins, ties, losses,
geometric means of per-stream ratios, worst cases and ratios of summed
medians. Report both runtimes separately. A ratio above one favors the API.
Keep every loss. The seeds are paired examples of a design, not independent
evidence of prevalence across other applications.

## Correctness and accounting

Reconstruct every complete tuple independently by list slice assignment.
Check an independent reference for each result. The receipt reference
uses a combined tax multiplier and quotient plus remainder. Balance uses
prefix sums. Robot uses Gaussian integer positions within the exact range
of binary64. Monitor walks the bits, manifest appends to a bytearray and
peak compares readings individually. Compare all results after each
stream to catch changes to older answers.

In a separate pass after the timed calls, count actual projection and merge
calls in MemoFull, Snapshots, Blocks and Edits. Check API counters against
those wrappers and verify the partition of projected, cached and retained
items. Built-ins can perform reductions with no calls to the supplied merge.
The fused Full control receives the sum of current sequence lengths. For
Specialist the report derives task-specific counts from the edits and
the declared loops. These are calculated charges, written ledger leaves,
commands followed, bits split, lines formatted and joined, or readings
scanned. Additional costs such as shifting arrays, combining blocks,
constructing keys, copying output bytes and bookkeeping remain in elapsed
time. There is no conversion rate between the count types.

## Source and evidence

Freeze the protocol, runner, tests, scenarios, controls, tables and three
package modules before measuring. At freeze time the package copies must
equal the production sources byte for byte. Later reproduction uses these
copies alone. The source lock includes inputs, outputs, order and work
commitments. Per-stream digests hash the length-prefixed ASCII Python
representations of exact integer, bytes and tuple values. Each prefix is
eight bytes in big-endian order. Files use canonical compact, sorted-key
JSON with their own record checksum. The checks detect drift and cannot
authenticate a clock or prove who recorded it.

`--verify` checks the files, source lock, coverage, runtime fields,
commitments and all clock shapes. `--replay` also regenerates the streams,
checks every method without a clock and recomputes the work counts.
See the [reproduction commands](README.md).
