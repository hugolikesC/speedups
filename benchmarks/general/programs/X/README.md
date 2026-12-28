# Reusing comparison outcomes across two changing limits

Each job is an immutable tuple `(operation, data, requests)`. Each request
supplies two nonnegative integers up to 256 bits. All three functions
return a tuple of full, ordered replies. No state survives a job.

* **pages** takes `(line_height, word_widths)`. Widths include spacing.
  Pack consecutive words greedily within a width and lines within a
  height. Always place at least one word per line and one line per page
  if anything remains. Return pages of exclusive word ends. Line height
  is positive.
* **jobs** takes priority-ordered pairs of CPU and memory requirements.
  Accept each job if both cumulative costs fit, skipping failures.
  Return accepted zero-based indices.
* **pulses** takes integer samples. Starting armed, emit the index of a
  sample strictly above the trigger and disarm. A later sample at or
  below reset rearms the detector. Requests give reset first.

All data values are nonnegative integers. The examples use three short
sweeps of nearby settings for each application. The fourth job uses
widely changing budgets on the same job list.

## Reuse rule

Every dependency on a limit is a comparison of the form `limit >= need`.
The optimized evaluator runs the direct kernel with two objects that
record the largest successful requirement and smallest failed requirement.
The resulting half-open ranges form a rectangle. Any point inside it
gives the same first decision. Inductively the same prior decisions yield
the same next requirement, even with short-circuiting. Thus the complete
answer is valid throughout the rectangle. This rule cannot cover hidden
inputs or returning an arithmetic function of the limits themselves.

For example, jobs `((5, 4), (1, 3), (2, 1))` under budgets `(7, 5)`
return `(0, 2)`. The first and third jobs fit. The second fails its
memory check at 7. CPU at least 7 and memory in [5, 7) certify that
whole decision sequence. The later request `(8, 6)` can share the reply.

## Costs and controls

Direct evaluation scans the fixed input once per request. The stronger
controls use the following application-specific setup inside the job.

* Pagination builds prefix widths and uses binary search per line.
* Admission builds two prefix totals to take the maximal initial run in
  bulk. It checks later candidates until either resource falls below its
  smallest requirement.
* Pulse detection sorts the distinct levels. A pair of binary-search
  ranks identifies every comparison, allowing one scan per distinct
  rank pair. The table can grow to the number of distinct pairs requested.

The common policy checks up to four rectangles in recency order. A hit
moves one record to the front and reuses the immutable answer. Each
miss needs a scan with a Python comparison method per tested dependency.
Three initial credits pay for these scans. Each hit restores one credit,
up to six. On a miss without credit, prepare the strong control and use
it for the remaining requests, including this one. All setup and
maintenance happen inside the call.

A clustered stream can repay the extra checks by skipping scans. Small
rectangles or repeated changes can make recording a loss. An early run
of misses can also disable reuse before a stable period. Beyond the
returned stream the reuse layer retains four answers and fixed metadata.
Fallback adds the corresponding control's index and scratch space.

Run `python3 -B check.py` from this directory for differential checks,
including exhaustive small grids, equality boundaries and saved replies.
