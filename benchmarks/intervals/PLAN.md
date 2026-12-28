# Transfer test for a shared interval engine

## Question

Does one frozen generic algorithm, with a fixed adapter for each
problem, help on independent applications across three online request
families? The families update top-k rankings, evaluate runs of state
transitions and answer static range-minimum queries. This trial makes
no selection among generic implementations.

Freeze `interval.py`, `adapters.py`, this plan, the comparison and
reporting code, checks and shared trial helpers before opening the
transfer applications. Development checks may use the known cases,
direct controls and independent audits without reading a selected
implementation. Keep the freeze and the earlier family choices available
for verification. An offline check cannot establish publication order.

## Inputs and competitors

Use the [shared family protocol](../BULK.md) without changing its samples.
Run sets, runs and lookups in that order. For each family, development
uses six streams on each of seeds 346121 and 680213. Transfer uses eleven
independently supplied applications on seeds 796553 and 503111. There
are 36 development streams and 66 transfer streams. The two seeds for
one application share code. Transfer here means new applications
relative to development. They are also used in the family trials.

| Label | Factory |
|---|---|
| Direct | The family's Whole baseline |
| Basic | The family's Basic baseline |
| Chosen | One fixed family engine from its original CPython 3.13 development choice |
| Generic | The same adapters.make with the family name bound before timing |

Reproduce each family choice from the exact integer product of doubled
development medians, breaking exact ties alphabetically. Use the same
choice on both runtimes. The earlier application specialists do not
compete here. All four methods run anew. The recorded controls from the
earlier trials supply comparison identities and reference evidence only.

## Measurement

Use ordinary GIL CPython 3.13 and 3.15, with PYTHONHASHSEED set to
280173 and automatic cyclic collection enabled. Record each split
separately. Verify each matching family record for the runtime's major
and minor version. Check source pins, choices, seeds, stream sequence,
application analysis, request counts, input digests and reference digests.
The engine sees the specification at construction and only the current
request on each call.

Each method starts a new engine per pass. Collect garbage before a stream
and generation zero before each pass. Run one excluded warmup per method
in table order, then two four-round Williams squares. For each square,
rotate offsets (0, 1, 3, 2) modulo four by each start index. Visit the
four starts in SHA-256 order of the ASCII family/stream/block/start
key. Within each square every method appears in each position once
and each ordered neighboring pair occurs once.

Start the nanosecond clock before construction. Take an intermediate
reading after the first complete reply. Keep all replies, delete the
engine, then stop. The full cost includes the intermediate reading.
Check every retained answer's exact built-in types, value and order
outside the clock against the family validator's ASCII representation.
Untimed replay additionally checks each reply immediately. Generation,
imports, prior verification, checking and reply disposal are excluded.
Save raw pairs of full and through-first-reply nanoseconds, separately
identifying the warmup.

## Interpretation

The primary comparison is the geometric mean of **Chosen time divided
by Generic time** over all transfer streams, separately per runtime,
using the full per-stream median of the eight measured values. Report
the same measure within each family and against both other controls.
Give every stream equal weight in geometric means. Also report sums
of medians, ratios of sums, individual ratio extrema, strict wins,
exact ties, losses and every stream where any alternative was faster.
Classify by integer sums of the two middle values before rounding.

Repeat the tables for first-reply costs and for development as separate
diagnostics. Never pool the two interpreters. A ratio above one favors
Generic. Aggregate gains can coincide with losses for entire families
or on small requests. This comparison measures the engine with its
adapters and cannot isolate the contribution of a single algorithmic
step. It excludes memory, concurrent use and application-specific tuning.
