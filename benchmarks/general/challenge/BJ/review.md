# Static ranges in prefix coordinates

The two-half index transfers well to many ordered queries on one fixed
sequence. The strongest challenge is the cost of its general merge. Some
applications permit a change of coordinates that removes much of that work.

**Schedules and peaks.** Let P[i] be the duration or sample sum before item i.
Both answers use the largest A[i] + B[j] with i ≤ j in the requested range.
For peaks take A[i] = −P[i] and B[j] = P[j+1], allowing zero as well.
For jobs take A[i] = release[i] − P[i] and B[j] = P[j+1] − due[j].
At job j, lateness is B[j] plus the maximum of the entering offset
t − P[lo] and all A values through j. Final completion adds the last offset
to P[hi+1].

The competitor keeps the dyadic cuts but builds three-number profiles by
directional sweeps. Extending left adds the new A to the largest B in the
extended range. Extending right adds the new B to the largest A. Each
extension computes a single candidate sum. A crossing pair takes
the left maximum A and right maximum B. Repeating one endpoint in a singleton
query is harmless because the normalized offset update is a maximum.

**Stencils.** Sweep once from zero to get the row V[i] before each update.
Two rows through the same update have their XOR difference masked by keep.
Thus the result is V[hi+1] XOR the entering difference (row XOR V[lo])
masked by the interval AND. Overlapping power-of-two windows suffice because
AND is idempotent. For 112 items this builds 552 window ANDs after 112
prefix updates. It never reorders the original toggle operations.

Both indexes use O(n log n) setup and space with O(1) work per query.
When a sample of at most 12 ranges predicts too little work, the competitor
scans directly. The estimate can miss a later change in range lengths.
Short ranges, infrequent queries and changing data can erase the benefit
of indexing. The alternative reductions require the specific algebra above.
No elapsed performance follows from these operation counts.

Run `python3 -B check.py /path/to/trial.py` to compare complete ordered answers
and their types for both seeds and supplemental intervals.
