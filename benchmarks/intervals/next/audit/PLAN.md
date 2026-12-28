# Independent interval audit

Freeze the implementation and corpus before opening candidate sources. The same 27 traces and 1,204 valid operations apply to each submitted implementation. Every algorithm starts with a fresh module per trace. Two live engines with different transition parameters can share one input tuple. The reference is independent of candidate and base internals. The original Interval must also match every trace before checking entrants. This is a supplemental correctness exercise with no clocks or ranking.

## Domain

The public [interval API](../../API.md) governs valid operations. Use exact tuples of immutable items, ordered queries on half-open intervals and repetitions at a fixed original offset. Replacement positions can repeat. Last write wins. Empty edits and clear must preserve the data. Both mutators return None. Empty work preserves state and the supplied identity. Check complete outputs immediately and again at the end. Require exact types, including the difference between False and zero. Do not send malformed jobs to candidates. Reject malformed serialized traces before execution.

The small transducer in oracle.py emits a color and an alert at each event from the prior state, absolute position, application salt and item. Three associative contribution laws cover different requirements.

* **dye** represents an arbitrary function over five colors. Joining two opaque summaries applies the first mapping and then the second. Identity preserves every color. For a repeated event, independently advance each input color together with the transducer state until a pair repeats. Jump whole cycles and take the residual state.
* **bands** retains length and the number of same-color runs, both capped at seven, plus the first and last color and the earliest maximum-priority alert. Joining nonempty adjacent summaries loses one run when colors match at the seam. The combined run count cannot decrease relative to either side, so clipping before each join is exact. Ties choose the leftmost event. A nonconstant periodic tail contributes enough changes to saturate the count after seven full copies. A constant period adds no new runs after its first copy. Keep the transient, at most seven copies and the partial tail. This preserves both endpoints, the winning alert and all saturated quantities. Compute the outgoing state separately by cycle position.
* **last** retains the rightmost present typed value. Absence is None. Last-present selection composes associatively and some legitimate values are falsey. The state oracle follows the finite-state cycle while a repeated item's value stays fixed.

The oracle iterates ordinary intervals in order. It uses no optimized tree, memo table for ranges or binary lifting. The self-test checks the repeat shortcuts against separate binary composition up to 2⁶³−1 and checks splits including both identities.

## Design and limits

Use the nine fixed profiles seeded with 8819, then nine traces on each of 709617 and 401293. Vary widths, state counts, offsets, seeds, positions, interleavings, typed equal values, saturation, repeated updates, clipped leaves and huge counts. Include both explicit and default state arguments. The operation count is fixed by corpus.py. The callback guard allows 1,500,000 scanned items plus joins per lane and trace. A guard stop is inconclusive. It is not evidence of a numerical error and cannot prevent an algorithm from looping or allocating excessively outside callbacks.

Store the first discrepancy per source. Re-execute from fresh modules while trying ordered command deletions, batch simplification, coordinate compaction, smaller parameters and arguments. Keep only a failure of the same phase, operation and category. Stop after 180 simplification runs. Mark a witness one-operation minimal only if a final complete deletion sweep preserves no such failure. This is a local property, not a global minimum. Replay repeats that sweep for marked witnesses. An unstable result needs independent inspection. Passing this finite audit cannot prove correctness, memory bounds, purity or the absence of workload specialization.
