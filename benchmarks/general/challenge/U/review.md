# When nearby limits share an answer

The submitted comparison recorder can transfer to deterministic programs
whose only use of a request is to compare it with cutoffs. A hit is safe
because the same earlier comparisons force the same later cutoffs. The
strongest risk is paying Python-level interception on many decisions when
a domain index can skip those decisions entirely.

The independent competitor builds its indexes from the fixed data and
consumes requests in order. All state is local to one call.

* **Wrapping.** Binary search over prefix sums finds each exclusive row end.
  The largest width of a multi-item row and the smallest width that would
  admit another item bound the answer. A mandatory single oversized item
  imposes no lower bound. Store at most 128 intervals.
* **Admission.** Binary search finds the first rejected job. A monotone
  stack links each rejection to the next strictly cheaper job. Intervening
  costs cannot fit. Each prefix keeps one recent interval from final spend
  up to the smallest rejected total, exclusive. Scattered budgets can
  repeatedly displace that entry.
* **Transit.** For each hop count, propagate improvements to the smallest
  achievable maximum edge delay. Extending an unchanged value cannot improve
  a neighbor again. Simple paths suffice, so at most V − 1 rounds are
  required. Sorting strict improvements by delay gives the exact distance
  vector after each threshold, including simultaneous changes. Lookup then
  needs one binary search. This can cost O(VE) edge visits plus sorting and
  O(V³) snapshot entries. Above 64 vertices the competitor instead keeps
  just the most recent breadth-first search interval.

The graph index may lose on short streams because it constructs answers
for thresholds never requested. Interval reuse itself weakens when requests
frequently cross decision boundaries. The competitor needs separate domain
logic for each application. Neither method has a universal advantage.

Run `python3 -B check.py PATH_TO_TRIAL_PY` to compare complete ordered
answers, exact tuple and integer types, and stability after subsequent calls.
