# Interval errors after restarting a drum pattern

A sequencer test places one synthetic trigger at each of n grid positions. Playback can start at any position. For each pair of distinct triggers, the test considers every start at or before the earlier trigger. The loops select the later trigger, the earlier trigger and the playback start in that order.

A trigger k positions after restart has a simulated timestamp error of a times k plus b times k squared, in microseconds. The seed selects the signed drift and curvature. Subtracting two timestamp errors gives the interval error. Factoring the difference of squares lets the loop use the separation and the sum of the two positions relative to restart.

The result sums squared interval errors in square microseconds. All starts and pairs count equally. The synthetic model omits random jitter and missing events.
