# When repeated decisions hide a state change

## A floor inside a coast

The tank description floors the depth after each tick. It gives no explicit
lower bound for the initial reading. If that reading can be negative, the
proposed coast can skip a floor operation. The smallest failure found uses
zero pump speed, inflow one and two ticks.

    ("tank", (-2, 0), ((1, 2),))

The literal simulator and the independent reference reach depths zero and
one. The accelerated version adds two to the original depth before applying
the floor and returns zero. Splitting the run into two one-tick runs
restores the correct answer. Extending it to 22 ticks makes all three
reply fields differ.

| Run from depth −2 at speed zero | Final depth and speed | Energy | Speed events |
| --- | --- | ---: | --- |
| Literal, 22 ticks | (20, 1) | 1 | one byte of value 1 |
| Accelerated, 22 ticks | (20, 0) | 0 | empty |
| Accelerated, 1 then 21 ticks | (20, 1) | 1 | one byte of value 1 |

For a positive net increment f and starting depth d below −f, flooring
the first tick discards the deficit. Later ticks start from zero. A
single floor after t ticks returns zero while d + tf remains nonpositive,
delaying the first increase. At least two ticks are necessary to see the error, and −2 is
the closest integer depth to zero below −f for a positive integer f.

A narrow fix is to evaluate the first active tick literally when depth
starts below zero. Skip any zero counts, preserve its tally and event, and
advance the rest from its nonnegative result. Clamping the input before
the first tick could instead create a spurious increment. The audit's
adapter passed all 68 signed-entry checks. If initial depths are required
to be nonnegative, that precondition excludes the failure. All 5,429
ordinary cases agreed. The distinction also matters for a stock simulator
that imports a negative inventory balance before enforcing a floor.

## A missed dispatch block

Two frequent winners can alternate for thousands of jobs while a third
slowly catches up. Take weights (a, a, 1), zero credits and no previous
winner. After k pairs of workers 0 and 1, credits are (−k, −k, 2k).
The next first deposit lets worker 0 win if a ≥ 3k + 1, including the
lower-index tie. The second lets worker 1 beat worker 2 if 2a ≥ 3k + 2.
The first bound implies the second. For a = 6144 the first 4096 jobs
alternate exactly. Job 4097 breaks the pattern.

The minimum possible credit period is 2a + 1 since the third weight is
one. The weights also miss both the near-equal and dominant-worker tests.
Thus the submitted algorithm takes 4096 scalar decisions. The same holds
for a = 2 raised to 2048, where each decision also manipulates wide
integers. The output still contains 4096 bytes in both examples.

The audit implements a two-job probe for arbitrary positive weights and
starting credits. Record the winning margin against each rival at each
deposit, subtracting one when a tie would favor the rival. If the pair
repeats, the state changes by its observed credit displacement. For each
comparison, subtract the winner's displacement from the rival's to get
erosion e. For e positive and initial adjusted margin m, at most
1 + floor(m / e) copies including the probe are safe. Nonpositive erosion
adds no limit. The minimum of the four bounds and remaining full pairs
keeps every comparison true by induction. Apply the displacement that many
times, repeat the two bytes and account for changes at joins.

Both examples required two probe decisions and four margin tests.
This is a possible extension of the existing guard method. It needs a
fallback. With equal weights and 300 jobs, the pair probe took 300
decisions and 600 margin tests while the submitted method can replay
after three decisions. Prefer an available short exact period, then try
a pair only when a longer run could repay the probe. A scheduler with
fixed replenishment and fixed charges per choice can use the same proof.
A charge depending on current credit would invalidate the translation.

## Reproduction and scope

Run audit.py with trial.py then improved.py as the two positional
arguments. It deliberately exits with status 1 on the signed-entry
mismatch. Neither implementation is changed. No timing is used.

The independent reference evaluates each tick and compares full states,
tallies, ordered bytes and nested types. Replies are checked again after
subsequent calls. The 5,429 ordinary cases include an exhaustive small
credit and weight grid, neighbors of debit and priority boundaries, a
cycle crossing the packed tally boundary, tank thresholds and changing
print levels with both bounded and transient errors. The additional
68 signed cases produced 14 disagreements in the submitted tank method.
The original matched the reference in all 5,497 cases. The two-job
probe matched all 3,483 dispatch replies. These checks are bounded and
establish no elapsed-time advantage.
