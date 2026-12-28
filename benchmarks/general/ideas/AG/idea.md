# Reuse the last result by checking the reads that produced it

A pure job may do considerable work after consulting just a few records.
Save the ordered reads and one immutable answer. On the next job, resolve
those roles against the **current** catalog. If validation fails, feed the
already fetched prefix, including the new first difference, to the restarted
job. This avoids fetching any record twice because of a failed check.

## Contract

Use one `Last(build)` per serial operation and call `apply(version, resolve)`.
The baseline is `direct(build, version, resolve)`.

* `build(version, read)` is total and deterministic by value. It returns plain
  bytes. It can compute between reads, choose later roles from earlier
  answers, repeat reads or finish without any. It cannot observe object
  identities, other inputs or the stamp hidden by `read`. No side effects,
  reentry or retained readers. Output identity and allocation are unobservable.
* The version is an exact operation and option descriptor. Keep the builder
  fixed. Any policy change must appear in its inputs or start a fresh lane.
* During a call, `resolve(role)` maps a logical role to a current physical
  record and returns an immutable pair `(stamp, payload)`. All three fields
  and the version are plain bytes. Only the payload reaches the builder.
  The source stays stable for the call. Only roles requested on the current
  execution path need exist. Neither catalog positions nor recycled local
  stamps establish equality. Both stamp and payload are compared exactly.
* The application supplies the same role lookup to both implementations.
  If no such lookup exists, include the cost of constructing one. A full
  catalog traversal per job to recover roles can eliminate the benefit.
  Keep request IDs and output positions outside the reusable computation
  unless they affect its value, in which case include them in the version.

## Why replay works

Equal versions imply identical behavior up to the first read. Equal observed
payloads imply the same next read or return, by induction. Thus every probe
is valid. A complete match certifies the returned bytes. At a mismatch at
read i, the direct execution still requests that role. The first i−1 saved
payloads equal the current ones, and the freshly fetched i-th record supplies
the new answer. Restart with these i replies, then resolve normally.
The old suffix is never consulted. A version change skips all old reads.
**Every job issues exactly the direct sequence of resolver calls**, even on
misses. Jobs return in input order. Discarding an entry only forces work.

## Costs and admission

Let R be the record cap and B the raw byte cap, both nonnegative. Defaults
are 4 and 320. Charge the version, every role, stamp and payload, and the
output, even for repeated references. One entry survives, with O(R) tuple
and list overhead in addition to B. No catalog, resolver or ID table is
saved. On mismatch an old list and a prefix list can briefly coexist.
The first changed record can be arbitrarily large and is borrowed during
the restart. Builder workspace, source data, current answer and caller-held
results are separate. The cap bounds retained logical bytes, not process
memory. The diagnostic counters are separate from the reuse policy.

For q reads, the usual lookup cost is paid q times on either path. Checks
cost O(R + B) in the worst case. A miss adds the original build, O(q)
reader bookkeeping, up to R log slots, a sizing pass over any restarted
prefix and one replay per prefix element. Prefix slicing copies references.
Retiring an entry releases O(R) references. A hit builds no new log or
output. The first job pays for a full build and recording. After three
consecutive builds without a hit, or one over-budget build, discard the
candidate and run the next five jobs directly. Set `pause=0` to disable
the pause. This rule only uses past events.

Break even when the sum of skipped build costs, excluding the unchanged
resolver calls, exceeds lane setup, dispatch, validation, replay and log
maintenance across **all** jobs. For an isolated eight-job run with equal
body cost C, seven saved bodies must pay for setup, one cold recording and
seven validations. A caller that already knows the complete small argument
tuple can simply memoize that tuple and avoid read interception.

## Reproduction and counts

Run `python3 -B experiment.py` and `python3 -B check.py` here on Python 3.10+.
The programs compare full bytes and exact resolver order on every job.
Each demonstration shares fixture setup between paths. It creates 8,192
catalog rows once, then writes four bindings and four rows per job. A sliding
window of four dispersed addresses reassigns three previous IDs at each
step. Only three rows are read per job. The unselected branch changes every
job. Neither path indexes the entire catalog again.

The positive fixture uses six runs of eight jobs. Successive boundaries
change the payload under the same stamp, the stamp alone, the selected
role, the operation version, then the last parameter. The three bodies
produce a 256-byte intensity table, optimal line breaks minimizing summed
squared slack for 64 word widths, and a 12-node all-pairs distance matrix
with per-edge fees. Demo inputs fit the byte outputs and each word fits a line.

| Body and counted unit | Direct units | Reuse units | Output bytes built, direct / reuse | Compared bytes at most | Peak charged bytes |
|---|---:|---:|---:|---:|---:|
| Palette samples | 12,288 | 1,536 | 12,288 / 1,536 | 366 | 267 |
| Candidate line ends tested | 14,448 | 1,806 | 776 / 97 | 3,094 | 90 |
| Route relaxations | 82,944 | 10,368 | 6,912 / 864 | 6,614 | 297 |

Per 48 jobs in each row, both paths make 144 resolver calls. Builds fall
from 48 to 6, including first use. Reuse performs 322 field equality checks
including replay role checks. It writes 18 log slots, sizes and replays
8 prefix elements, stores 6 entries and drops 5. Job one accounts for
one build, three reads, three slots, one store and no comparisons.
Compared bytes are an upper bound from equal-length operands, since equality
may stop early. Output bytes count newly built answers. Both paths deliver
all 48 answers. These counts do not estimate elapsed time.

## Limits and negative cases

* Alternating the final width every job yields zero hits. Both paths build
  48 times, make 144 reads and test 14,352 candidate line ends. The pause
  reduces checks from 470 to 120, log slots from 144 to 54 and prefix
  replays from 141 to 36. It bypasses 30 jobs. With a 16-byte cap no entry
  fits, so eight attempts write eight slots and 40 jobs bypass recording.
* Stability immediately after three changes defeats the pause. For input
  values 0, 1, then fourteen copies of 2, hits fall from 13 to 7 out of 16.
* A builder returning its only read already does almost no work. Even 47
  hits in 48 jobs still require all 48 reads plus 141 equality checks on
  up to 6,016 bytes. Prefer direct execution for known trivial operations.
* Hidden state breaks correctness. For example, a formatter consulting an
  untracked locale can incorrectly reuse the previous language. A mutable
  record or a retained view of a large buffer also violates the contract.

The checks include 1,089 ordered pairs of branching jobs, inaccessible old
branches, repeated reads, oversized changes, empty traces and cap boundaries.

## Related techniques

This combines familiar ideas from memoization, dynamic dependency tracking
in incremental builds, and replay of recorded reads. The reusable detail
here is a single bounded trace over logical roles with the first differing
response included in restart. It needs neither a history of prior jobs nor
a dependency graph over all catalog IDs. No novelty claim is intended.
