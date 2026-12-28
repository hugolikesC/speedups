# Reusing an ordered calculation after an edit

A warehouse corrects three invoice lines out of 8,192. A robot receives a different turn near the end of its route. A monitoring display drops the oldest samples and adds new ones. In each example a caller wants the answer for the entire sequence again. The [ordered editor](../../../docs/accelerated-edits.md) can keep results for the parts that stayed the same. The new code runs faster, though simple alternatives still win.

## A calculation with two rules

First, the result for a record depends only on that record. Second, adjacent summaries must combine in order with an associative operation and a two-sided identity. A robot's movement can be represented by a displacement and a rotation. A turn changes how the following displacement is interpreted. Grouping two neighboring instructions together is safe. Exchanging their positions can send the robot to the wrong square.

The implementation stores short blocks of records and their projected values in a balanced tree. Each internal node carries the combined summary of its two children. An explicit edit can change a single block and the path back to the root. The transaction prepares changes before committing them, so an exception can leave the previous sequence usable. A separate cache can share a projection between repeated equal records.

## When the caller supplies a snapshot

With a new complete sequence, the editor must find the changes itself. The revised code trims matching ends, looks for a few distant replacements and tests whether a long stretch has simply shifted. A short probe can suggest an alignment. The editor compares the entire region before preserving it. This guards against repeated patterns that happen to agree at the probe positions. Matching values must also have the right types and floating-point representations.

There are two versions. Portable Python can use iterator operations to find a matching run. Optional native helpers carry out exact comparisons, validation, lookup and reduction loops. Both still use the supplied callbacks. Expensive Python functions and large output values can dominate either path.

## Comparing the right costs

The [first study](RESULTS.md) tested seven generated applications with two seeds each. The initial checked version lost every explicit-edit comparison to a block editor. We changed the implementation and registered [a second test](next/PLAN.md) with two fresh seeds per application. Each candidate had to beat the original by at least 1.20× on both the geometric mean and the ratio of total times. No individual ratio could fall below 0.80×. We applied the test separately to full snapshots and explicit edits on CPython 3.13 and 3.15.

Both versions passed every condition. On snapshots, summing job medians, the Python path improved by 5.65× and 5.70×. The native path improved by 13.10× and 12.67×. With explicit edits those ratios were 1.71× and 1.83× for Python, and 3.34× and 3.16× for native. Each of the 14 comparisons in every group favored the new code over the old package. The [full results](next/RESULTS.md) include startup through the first answer, individual losses to controls and the cost of every subsequent reply.

## Where it belongs

An invoice example on 3.13 took 201 ms for the old snapshot path and 3.24 ms for the native one. A full calculation took 15.51 ms. When edits were already known, a specialist finished in 0.40 ms against 1.92 ms for the new native editor. Knowing the edits is itself an advantage. A program that starts with full snapshots has to pay to find them.

The faster explicit-edit control won ten of fourteen jobs against the native engine on each build. Use a running total when a cheap inverse is available. Try ordered summaries when a local change would otherwise force expensive repeated work. These measurements come from one shared arm64 Mac. The clocks included stream setup and all replies, with native compilation and loading charged separately.
