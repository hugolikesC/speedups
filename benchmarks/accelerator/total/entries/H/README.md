# Find long cycles with a short probe

`run` requires pure, total callbacks and homogeneous exact integers, strings
or bytes at each key stage. Verified constants need one result. Other
batches under 64 items use nested maps.

For larger stages, let w be the integer square root of the length. Sample
indices below w and multiples of w. For any gap d, the first multiple at
least d pairs with a prefix index exactly d places earlier if it exists.
Two duplicates trigger verification. A confirmed period allows tuple
repetition. Otherwise a dictionary restores order if at least one third of
positions repeat.

In `check.py`, 4,099 cyclic labels need 997 calls per stage. Another input
hides 3,969 identical values outside the sample. Both callbacks run 4,096
times despite only 128 distinct keys. The prepared tuple costs linear space.

Run `python3 -B -S check.py`.
