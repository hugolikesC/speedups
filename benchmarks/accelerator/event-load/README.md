# How much time does a process spend at each load?

A schedule contains start and end times and signed changes in how many units are occupied. The output is a histogram of net load. A negative level can represent released capacity. Gaps, simultaneous changes, cancellations and zero-length events all matter. The question asks only for durations, so an interval with no changes can be counted in one operation.

[Results](RESULTS.md) · [Short report](SUMMARY.md) · [Selection](CHOICES.md) · [Audit](audit.py)

## Problem

Use a plain integer horizon from zero to 10¹⁵ and a tuple of up to 200,000 events. Each event is an integer triple (a, b, w) contributing w on [a, b) with 0 ≤ a ≤ b ≤ horizon and |w| ≤ 1,000,000. For every observed load return one (load, duration) pair. Durations are positive integers and pairs are in a tuple sorted by increasing load. The sum of durations equals the horizon. The sum of load times duration equals the sum of the signed event areas. Empty time yields an empty tuple. On an eight-tick timeline, events (1, 5, 3) and (4, 7, −4) give ((−4, 2), (−1, 1), (0, 2), (3, 3)).

## Before the comparison

Check 24 general methods against independently sorted changes, consolidated boundaries and small dense arrays. Use 576 generated cases, 192 challenges and 24 applications over several seeds. Each call gets an already valid immutable input, without a saved index, sample or warm-up. The clock includes local work from function entry through the returned tuple. Generation, imports, validation and answer checking are separate.

Screen every method on 24 familiar applications with 4 events in 12 ticks, 64 in 2,048, 512 in 100,000 and 2,048 in 10¹⁵. Use three shuffled blocks on each input and rank by sum of per-job medians with alphabetical ties. Publish the two finalists and a fingerprint of 24 further applications before opening them for measurement.

## Confirmation

| Scale | Events | Horizon |
| --- | ---: | ---: |
| Short | 4 | 8 |
| Middle | 128 | 4,096 |
| Large | 1,024 | 200,000 |
| Long | 4,096 | 10¹⁵ |

Use all 48 applications with distinct confirmation seeds. The finalists face an endpoint sort, a dictionary of net changes, a dense difference array with a standard histogram, each application's ordinary direct implementation and a specialist written for each familiar application. Omit both dense controls at the largest horizon. The two passes use CPython 3.13 and 3.15 on one Apple Silicon machine, with five shuffled blocks per job and reversed job and method order on the second pass.

Divide the sum of each rival's job medians by the sum of the selected solver's on the same jobs. Report all losses. A group meets the target against a rival only with at least a twofold gain on each pass and no loss greater than 10% in either. Measure exact answers and every observed level. No extrapolation from a tick count to unmeasured timing.

## Reproduce the checks

In a trusted checkout, run these commands in this directory with CPython 3.13 or 3.15. The audit with input checks reconstructs every job and its answer from the recorded plan. It does not launch another timed round.

```sh
python3 -IBS -bb check.py --extra
python3 -IBS -bb check.py --folder new
python3 -IBS -bb audit.py verify --inputs
```

To collect new measurements in separate files, use the archived selection and the measured application families. Use the first command to collect a new ranking for comparison. The two confirmation commands always use the original ranking.

```sh
python3.13 -IBS -bb screen.py local-screen.jsonl --measure --inputs
python3.13 -IBS -bb confirm.py 1 local-first.jsonl
python3.15 -IBS -bb confirm.py 2 local-second.jsonl
```
