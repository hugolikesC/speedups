# When is it worth trying a shortcut?

An alarm checks a 512-byte sensor frame for a jump of at least 32 between consecutive samples. A direct scan can stop on the first jump. On a quiet frame it reads every sample in Python. A single call to `bytes.translate` can delete the 32 consecutive byte values in the aligned band containing the first sample. If nothing remains, the largest possible difference is 31 and the answer is false. Otherwise the scan is still necessary. Even a step from 31 to 32 crosses a band boundary.

This creates a choice on every new frame. Checking the band first can save a full scan or add work before an early answer. The selector learns which route to take from earlier requests on the same device. It saves timings and counts, never the answers. No frame has to repeat.

## What changed the outcome

Three devices sent batches of 32 frames. One was quiet while the other two had jumps near the start. Halfway through, the quiet device changed. Without cost estimates, the selector took **468.4 ns per frame**, compared with 714.6 for always checking and 3547.0 for always scanning. That is 1.53× and 7.57× as fast, respectively. It beat both in all seven rounds.

The guard ran on 99.0% of frames from the first device before the change and 6.8% after it. On the second, the share rose from 1.0% to 97.3%. Pooling the devices into one history cost 715.0 ns per frame. Knowing the source mattered more than guessing the cost. With one frame per call and separate histories, the selector still beat always checking, 682.5 versus 814.9 ns.

| Workload | Direct | Always check | Online | With hint | Poor hint |
|---|---|---|---|---|---|
| Notices | 1166.6 | 125.9 | 158.8 | 155.8 | 184.8 |
| Tick sequences | 700.5 | 1890.8 | 717.5 | 737.0 | 822.6 |
| Sensor frames | 3547.0 | 714.6 | 468.4 | 483.1 | 506.5 |

The first two workloads have identical deferral patterns on all 21,504 matched positions. Both guards solve 30 of every 32 requests. A notice without a hyphen cannot contain a date shaped like YYYY-MM-DD, so a cheap string test usually avoids a regular expression. For 96 integer ticks, checking every adjacent pair for order can skip sorting. Python’s built-in sort already exploits ordered runs. Checking first lost badly there. Learning added 26.1% over always checking notices and 2.4% over directly sorting ticks.

## Learning without doing the work twice

A guard returns an exact answer or `DEFER`. Only a deferral needs the full computation after a check. Timing those fallbacks alone can be misleading because the hard cases may be concentrated there. Instead, two adjacent equal-sized blocks of fresh requests take opposite routes in random order. The selector compares direct time with the cost of checking, including any fallbacks. It halves the weight of earlier evidence and charges checking a 5% margin. It probes less often when decisions agree.

A simulation in the checks makes the blind spot concrete. Each check costs 5 units. One request in four defers and costs 100 more. Both streams average 30 units with checking. Direct work on the other three costs 1 or 60, giving direct averages of 25.75 or 70.

A supplied estimate of direct time lets the first batch try the guard throughout. The estimate influences up to six more batches before measured comparisons take over. On the first six batches per device, the frame cost was 620.2 ns without guidance, 486.7 with an estimate and 1194.2 with a poor one. Deriving the estimates is outside the timings.

Run `python3 -B check.py` and `python3 -B bench.py`. Times are medians of seven runs in nanoseconds per request on CPython 3.15. Each round shuffles the methods and uses distinct generated inputs. Timing includes setup of the selector, probes, routing and output lists. It excludes input generation and validation. These are measurements on constructed streams. Tiny requests, noisy timings or rapid changes can defeat the policy. Use a fixed route when its advantage is already known.