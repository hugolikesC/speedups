# Challenge to shared range scans

The queued reduction method transfers to associative summaries, including
order-sensitive schedules and painting. Its biggest risk is the cost of
finding and combining overlaps. Even a perfect common intersection can leave
sorting and many small joins competing with a single specialized index.

The competitor preserves request order and returns `None` for empty spans.
It discovers endpoints inside each invocation. When total requested length
does not exceed input length it scans directly. Otherwise it uses the
following properties.

* **Audio.** The greatest common divisor of endpoint offsets identifies
  aligned tiles. Use them when there are at most two tiles per query on
  average and each tile has multiple samples. Otherwise prefix sums give
  exact energy. Find the two largest squared samples in the input. An
  interval containing either has a certified peak, with the larger taking
  priority. Scan the squared slice on misses. The two planted transients
  certify all 96 candidate ranges per supplied job.
* **Scheduling.** Let S[i] be duration remaining from i to the last requested
  stop. For [a,b), subtract S[b] from both S[a] and the largest
  `S[i] + max(0, release[i])` in the interval. These give total duration and
  finish because each release constrains all remaining processing. A suffix
  maximum whose witness lies before b certifies that second answer.
* **Painting.** Dense tables store the effect at every boundary on either
  side of a common cut, or the midpoint when no common cut exists. Crossing
  requests compose two entries. Other requests scan backward.

Specialization costs up to linear row storage plus the request arrays.
Scattered peaks, late release maxima and paint spans missing the cut can
force repeated scans. The generic method needs less index space when there
are few requests. This comparison establishes no elapsed-time ranking.

Run `python3 -B check.py PATH_TO_TRIAL_PY` for full differential checks.
