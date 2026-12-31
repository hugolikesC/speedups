# Range summaries at requested boundaries

Compute each distinct request once. Scan short ranges directly, lowering the cutoff for dense batches. Sort the remaining endpoints and sweep from left to right. Every open range contains the entire piece between consecutive endpoints, so one minimum, maximum and sum suffice. Skip uncovered gaps.

Save the cumulative sum at each start and subtract it at the end. Keep candidate minima in increasing order. A smaller or equal minimum removes older, larger or equal candidates because any open range containing them also includes the new piece. When no range starts at this piece, a worse minimum cannot help. Binary search finds the first surviving candidate inside each range. Reverse the comparisons for maxima.

For n values and q requests, expected work is O(n + q log(q + 1)) with linear space. Disjoint ranges can spend more on sorting and bookkeeping than direct scans.
