# Independent range-query competitor

The numeric method sorts nonempty requests by descending start. The largest
remaining start selects a pivot. Take consecutive requests that contain it,
scan rightward once to the distinct stops, then walk left through the ordered
starts. Write into the original request slots. This specializes the updates
inside the loops and avoids separate fragment joins.

* For the queue, prepending a job changes the busy time and introduces one
  finish bound, its release plus the new total duration. The answer is the
  larger of the right half's standalone finish and the left finish plus the
  right duration.
* For pressure, both halves can contain the pivot because repeating one
  sample leaves the summary unchanged. The only cross-boundary candidate
  is left high minus right low. Scanning forward, a sample changes the
  largest drop only below `high - drop`. Scanning backward the corresponding
  threshold is `low + drop`.

For text, short excerpts use bounded LF searches. Heavy overlap justifies
splitting the document once and finding each distinct endpoint's line by
binary search. A complete line of global maximum width certifies the answer
immediately. After a bounded amount of speculative scanning, a hierarchy
of 16-line maxima handles unresolved interiors. For `n` characters, `L`
lines and `q` requests, expected work is `O(n + q log(L+1))` and storage
is `O(n + q)`.

The main risk is **repeated coverage across groups**. Numeric work is
`O(q log(q+1) + V)` where `V` sums the spans of the groups. Request both
`[i,i+1)` and `[i,n)` for each `i` in the first half of a document. Short
ranges force many pivots and the common suffix is read repeatedly. Both
grouping directions can lose here. Short disjoint ranges may also favor
direct execution because setup alone can exceed the work saved.

The overlap principle transfers to ordered reductions with small summaries.
The tighter inner loops and the text index depend on the specific operation.
A general reducer cannot assume those shortcuts.

Run `python3 -B check.py TRIAL_FILE` with the reviewed module.
The checks compare all ordered results and exact types for seeds 1 and 2,
retain earlier replies and exercise small exhaustive and adversarial inputs.
