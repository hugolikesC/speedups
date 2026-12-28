# Reusing answers while two limits change

The comparison recorder transfers well to deterministic programs whose
limits only affect comparisons. Its main vulnerability is that **the same
answer can survive changes to the decision path**. Recording every branch
can split one useful region into many small ones, then trigger a permanent
switch away from reuse.

Consider samples `(100, 8, 7, 6, 5, 4, 3, 2, 1, 100)`, trigger 50 and
resets decreasing from 8 to 1. Every answer is `(0, 9)`. The rearm index
changes each time. The submitted strategy makes three recording passes
then five distinct rank-cache passes. The competitor makes one pass and
seven range checks. This counts sample traversals on that example only.

The standalone competitor retains one recent solution per job and uses
three application-specific arguments.

* **Pulse starts.** Permit a later rearm. Before each subsequent start the
  reset need only reach the minimum sample from the old rearm through the
  sample before that start. Keep the old failed rearm tests as an upper
  bound so no earlier rearm occurs. Preserve the trigger decisions at all
  originally armed samples. Delaying rearm can then suppress only tests
  that would have emitted nothing.
* **Pages.** Binary-search cumulative widths for each line. Its last
  included word gives a lower bound unless the line has just one forced
  word. Its first excluded word gives a strict upper bound. Reuse line
  breaks independently of changes to page height.
* **Jobs.** Find the affordable prefix from two cumulative arrays. The
  final accepted totals give lower bounds. Each rejection supplies an
  upper bound on one resource. After two input lengths of residual visits,
  build links to the next strictly cheaper job for each resource. Every
  intervening job fails the same test, so a jump preserves priority.

The indexes take linear space and setup. A cold job request can still
inspect every item. Alternating distant presets can defeat this one-entry
cache while the submitted four-entry cache retains both. These shortcuts
require knowledge of each application and provide no general timing
guarantee.

Run `python3 -B check.py /path/to/trial.py` to compare full replies and
types on both supplied seeds, small grids and boundary cases.
