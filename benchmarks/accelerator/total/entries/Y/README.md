# Four-position windows for clustered repeats

Grouping raw keys can skip both callbacks. Grouping the prepared values can still save finishing work when every raw record differs.

For larger groups, each pass samples four adjacent positions at intervals of about twice the square root of the group size. If all sampled keys differ, it processes the group directly. If at least three quarters of the sample repeat, it computes answers for the sampled keys and tries expanding them across the group. A missing key triggers evaluation of only the remaining distinct keys. Moderate repetition prompts a full dictionary check before grouping.

Expansion restores input order. Expected grouping work and storage are linear. Cheap unique inputs pay for sampling and materializing intermediate values. If preparation preserves distinct keys, repeating each group of four keys immediately before switching to four new ones can defeat both passes. Widely spaced windows can miss every repeat.
