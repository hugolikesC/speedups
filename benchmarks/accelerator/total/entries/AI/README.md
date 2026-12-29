# Sampling widely separated repeats

For stages with at least eight keys, take w near the square root of the
length. Sample the first and last w positions and every wth position
from zero. For any gap d, the
first multiple of w at least d pairs with a position in the first window.
If that multiple lies beyond the end, use positions zero and d instead.
This exposes repeats at any period across the full sequence.

Distinct samples favor direct mapping. Weak repetition prompts a full
distinct count. Dense repetition seeds a dictionary immediately. Bulk
lookup restores order. If a key is absent, one repair pass fills missing
entries. New raw keys can use previously finished answers after preparation.

The prepared tuple and tables take linear space. In a 256-item batch,
distinct keys at both 16-item ends and every 16th position can hide 210
identical keys. Identity preparation then misses reuse at both stages.
