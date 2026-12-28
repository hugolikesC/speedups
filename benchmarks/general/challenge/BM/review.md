# One-sided reuse for a batch of settings

The submitted solver certifies an interval on each scan and can answer
online. For an immutable batch, the challenger sorts **positions** by
setting, evaluates them in ascending order and scatters the complete
answers back to their original positions. Duplicate requests keep their
places. Each scan needs only the next possible change.

* For wrapping, prefix sums and binary search find each line end. The first
  excluded token determines when the line could grow.
* For admission, the smallest spare time among accepted jobs is the safe
  increase in initial delay. A rejected job stays infeasible while earlier
  decisions hold. Expired leading jobs can be dropped permanently. If even
  the first acceptance fails at the next setting, skip the other slack tests.
* For thinning, a skipped point stays too close. The smallest squared
  distance of a retained interior point limits the reusable radius.

Induction along the unchanged decisions gives the same ordered answer
through each certified range, including equality for deadlines and distances.
This transfers to independent queries with threshold decisions and outputs
that stay constant between changes. Streaming queries cannot generally be
reordered.

**Main failure mode.** If nearly every setting changes the result, there
is little work to share. Sorting Q positions still costs up to O(Q log Q)
time and O(Q) space. For B scans of N rows, admission and thinning cost
O(BN) after preparation. Wrapping costs O(N) preparation plus O(log(N+1))
per reported line on a scan. Output references and distinct answer tuples
are materialized within each call.

Run `python3 -B check.py path/to/trial.py` on Python 3.10 or later.
