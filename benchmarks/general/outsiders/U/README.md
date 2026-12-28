# Chart simplification under a vertical error limit

This application uses the `hops` interface of trial U. A chart editor lets
the user drag the right endpoint of a trace. For each tolerance it needs
the minimum number of straight segments for every possible endpoint,
starting at the first sample. A segment may join two existing samples at
most eight sampling intervals apart. This span limit preserves local detail
even at low magnification.

Samples are equally spaced. Heights use units of 1/64 of a reference pixel.
Each forward edge represents one candidate chord. Its weight is the largest
absolute vertical error at an intervening sample, rounded up to a whole
unit. The generator computes it using integer cross multiplication.
Consecutive samples have zero error. With heights 0, 0, 1 the long chord
misses the middle sample by half a unit. The answer changes from (0, 1, 2)
at tolerance zero to (0, 1, 1) at tolerance one.

All methods receive the same immutable chord table and a stream of
nonnegative integer limits. Building the table from the samples is common
input generation. The data forms a forward graph with overlapping local
choices, unlike a general transit network. Every endpoint remains reachable.

## Two request streams

- The ordinary preview interpolates between zoom settings on a smooth
  synthetic trace. The tolerance is half a screen pixel converted to chart
  units and rounded down. Nearby zoom percentages can give the same limit.
- The adverse export sweep raises the tolerance in distinct steps on an
  irregular trace to explore detail loss. Frequent changes in eligible
  chords can limit reuse of earlier decisions.

## Specialist and limits

Starting at sample zero, the specialist extends paths one segment at a
time. For each endpoint it records a new tolerance only when the smallest
possible maximum error decreases. An earlier path with at most that error
can use every continuation of the later path, so discarded paths cannot
improve a minimum. Sorting the recorded tolerances in increasing order
then installs successively shorter paths. Each query uses binary search
to select the complete tuple at the last threshold it meets.

The index is built inside each call using only the graph. For V vertices
and E edges, extending paths takes at most O(VE) edge visits. With T distinct
recorded thresholds, sorting costs O(T log T) and snapshots store O(V(T + 1))
distance entries. Each query takes O(log(T + 1)) lookup work and one output
reference. Few queries or many thresholds can make the setup excessive.
The model bounds vertical error and horizontal span. It does not optimize
perpendicular distance or allow new vertices between samples.

Run `python3 -B check.py /path/to/trial.py` with a reviewed copy of the trial.
The checks compare complete ordered answers with repeated edge relaxation.
