# Reusing an ordered scan after a splice

A single insertion can move every later page. Test a page's distance from
**both ends** of the previous job. This gives two possible sources for an
exact output without building an index or asking the editor for a diff.

## Contract and algorithm

Use `Reuse().run(step, option, start, pages)` on an instance kept across jobs.
Inputs are complete snapshots. `pages` is a tuple of immutable pages, such
as bytes. `start`, the state carried between pages, and `option` are bounded
plain integers. A pure, fixed function `step(option, state, page)` returns
the next state and one immutable row. The reply is the final state and a
tuple of rows, one per occurrence in input order. Both engines use this
same interface. Calls are sequential. Sharing object identities is allowed.

Every dependency must be in those inputs. Bind changed logic to a new
function object. Specify the actual settings in the option. A mutable
closure, a reused external revision number or an implicit absolute offset
can give stale answers. If position affects a result, include it in the
state or page and expect less reuse.

Keep only the last job's inputs, reply and states at all page boundaries.
A different function identity or option forces complete evaluation. With
the same function, option, tuple object and start, return the entire reply.
Otherwise, if neither endpoint page is identical to its old counterpart,
skip searching on this job. This cheap guard can miss a large unchanged
middle when both ends change.

For old length m and new length n, try old indices i and i + m − n for
new page i, preferring the last successful alignment. Probe each distinct
candidate at most once. Require an in-range index, the very same page
object and equal **incoming** state. Copy the old row reference and take
its recorded outgoing state on a hit. On a miss run the function. Save the
new boundaries either way. Page identity suffices because both snapshots
are immutable and the old one stays alive throughout the scan.

For a single splice, the unchanged prefix retains its indices and the
suffix retains its distances from the right edge. As soon as the incoming
state agrees in that suffix, even a shifted suffix can be reused. An
induction on the new page index proves correctness for arbitrary edits.
Each hit supplies exactly what the function would return given the state
so far. A miss computes that value directly. Duplicates need no occurrence
tracking, since the current state distinguishes relevant histories. No
reordering or associativity assumption is involved. For example, doubling
then incrementing 1 gives 3, while swapping those pages gives 4.

## Evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with Python 3.10+. Both methods return full outputs. The harness compares
them immediately and after discarding the engines. The checks include
6,400 ordered pairs of tiny jobs and 1,200 random edited jobs.

Three different byte streams model quoted-text classification, detecting
abrupt sensor changes and charging for every item except each fifth one
in a basket. For each, start with 32 pages of 128 bytes, prepend a page,
insert two copies of an existing page, delete four, swap two, replace one
and repeat the last snapshot. Setup common to both methods supplies 33
distinct pages (4,224 payload bytes) and six distinct input tuples with
193 page references. Tuple slicing and concatenation also cost linear
reference copying. No content matching or edit history is supplied.

Each seven-job direct run makes 224 calls and visits 28,672 bytes. Each
computed byte produces one output byte. The first job costs both methods
32 calls and 4,096 visits. Reuse also stores 33 state references then.
The totals below include that cold job.

| Application | Calls | Byte visits | Candidate probes | State tests | Page hits |
|---|---:|---:|---:|---:|---:|
| Quoted text | 42 | 5,376 | 166 | 155 | 151 |
| Sensor changes | 44 | 5,632 | 169 | 155 | 149 |
| Basket rewards | 47 | 6,016 | 172 | 155 | 146 |

Each run also uses six endpoint tests, writes 199 state slots and returns
the last 31 rows in one whole-reply hit. Removing that last job leaves
the same reuse call counts against 193 direct calls. The direct method
appends 224 row references and copies them to tuples. Reuse does this for
193. Both allocate a bytearray and convert to bytes on every computed page.
No timing or wall-clock speedup is inferred.

## Costs and counterexamples

A new snapshot costs O(n) bookkeeping plus missed computations. Each
candidate includes a bounds test and at most one page identity check.
Counters separate incoming-state tests. Allow constant version checks per
job, one job record per new scan, n + 1 state references and linear work
to build the row tuple. A whole-reply hit costs O(1). Replacing the cache
may also release O(m) references and their payloads. During a scan both
jobs can be live. Afterwards one input, one output and one boundary list
remain, in addition to replies retained by the caller. Flattening the
returned pages would add output-size work to both methods.

Reuse pays when saved page evaluations and row construction outweigh the
probes, state storage, version checks and cache replacement over **all**
jobs. For example, excluding the repeated root, the sensor trace saves
149 page evaluations for 169 candidate probes, 155 state tests, six
endpoint tests and 199 state slots plus job management. Prefer `Direct`
for one-off jobs, tiny cheap pages or pipelines that always repack data.

Each negative trace has three jobs and 96 direct calls. Flipping one
quote changes every subsequent state, costing all 96 calls plus 64 probes.
Changing the option twice or rebuilding equal pages as fresh objects
also takes 96 calls, with zero candidate probes. Rotating the interior
keeps both endpoints but needs 94 calls and 64 probes. A full index could
find further matches at additional construction and storage cost.

Related techniques include incremental lexing with saved line states,
structural sharing in persistent sequences and memoization of pure
functions. This experiment combines those ideas with a bounded search
from both ends. No novelty claim is made.
