# Checking clip durations after archive migration

A recording has one cue mark per second. During migration, a new index gives each interval a small timing error. The seed selects a constant drift of 1 to 50 microseconds per interval in either direction.

An editor can cut a clip between any two distinct marks. For each end mark, the inner loop visits every earlier start mark once. Multiplying their index difference by the drift gives the change in clip duration. The report sums squared changes in square microseconds. Dividing by the number of clips would give the mean squared error when all clips are equally likely.

With four marks and two microseconds of drift, the six errors are 2, 4, 2, 6, 4 and 2 microseconds. Their squares total 80. The model assumes a uniform clock rate and excludes missed cues and jitter.
