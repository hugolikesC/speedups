# Counting overlapping byte matches

A word of length m fits inside [l, r) when its start lies between l and r minus m, inclusive. The solver groups distinct requests by word and scans sparse windows separately. For heavier reuse, it indexes starts between the outermost endpoints. Two binary searches count starts per interval.

Overlapping copies must align both endpoint bytes inside the shared part. The nearest repetitions of those bytes give two minimum shifts. Taking the larger is safe. A unique endpoint permits ordinary byte counting.

For regular hits, the solver verifies that shifting the matched region by the first gap preserves its bytes. Every hit then reduces to the first period, which contains only the first hit. Arithmetic replaces the list.

Only one index lives at a time. Many distinct words can require many scans, and dense irregular hits can need linear storage.

Run `python3 -IBS -bb check.py` to verify.
