# Stable selection with repeated scores

Call `run(score, post, k, payload)` once for the complete job. Each frame
applies its replacements, then returns either all final values for k equal
to zero or the k best position indices. Higher final values win and earlier
positions break ties. Both callbacks must be pure. A watched score must use
the supplied reader for every changing input.

## One frame

There are no imports, training calls or persistent tables. A short batch can
go straight through both callbacks. For larger batches the code looks for
repetition first among items and then among raw scores. On long sequences
it samples the two ends before deciding whether to build a dictionary.
Missing a repetition only adds calls. Sharing always requires equal integers.

When the number of distinct inputs is small, the largest final score can be
known before expanding the results. Finding k positions with that score in
the first eighth of the batch settles the ranking. For example, the check
repeats the integers 0 through 7 in order 256 times, halves each with integer
division and leaves the result unchanged. Eight score calls and four post
calls suffice. After grouping the whole input, the first 16 positions supply
the four winners at 6, 7, 14 and 15.

## A cutoff that handles ties

For a small k on a larger batch of n items, sort a prefix of length near
`sqrt(n * k)` and keep its k winners. The prefix always contains at least k
positions. A later position tying the kth score already has k earlier positions
ahead of it. Only strict improvements from the suffix enter the final stable
sort. The prefix winners retain their tie order and precede the suffix.
A single winner uses the first occurrence of the maximum.

For prefix length m and t strict improvements, selection costs
O(n + m log m + (k + t) log(k + t)). The bound is O(n log n) in the worst
case. A low prefix followed by high scores can leave almost the whole suffix
to sort. Large k uses an ordinary stable sort.

## Multiple frames

The job keeps final values by item and post results by raw score. A watched
miss records the keys that read each field. A real replacement removes those
keys from the value table before the next evaluation. An unchanged read path
must yield the same answer by determinism. Obsolete subscriptions from a
branch switch can cause extra misses.

On an unchanged item sequence, affected keys are refreshed even if the
answer stays equal. A previous ranking survives if every changed final value
was and remains strictly below the old kth score. Any other change in final
values triggers fresh selection. For full replies every final value must
remain equal to reuse the tuple.

Grouping takes expected linear work with ordinary hashing. Scratch space
is linear in the frame size. A multi-frame job also retains its fields,
distinct keys, distinct raw scores and observed field-to-key links, plus
the output. Frequent broad edits, mostly unique values, expensive integer
hashing or very cheap callbacks can make bookkeeping dominate.

Run `python3 -B -bb check.py` for hand cases and seeded comparisons against
independent per-position evaluation with a full sort.
