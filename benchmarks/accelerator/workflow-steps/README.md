# Total the cost of a long deterministic workflow

A workflow has one successor for each state. Moving out of a state incurs a signed cost. A question specifies the starting state and the exact number of steps. Return both the destination and the sum of all departure costs. For example, the path can describe repeating frames in a [sprite preview](applications/BT/README.md). A previewer needs the frame and total displacement at a particular point without drawing all earlier frames.

[Results](RESULTS.md) · [Short report](SUMMARY.md) · [Python interface](../../../docs/walk.md) · [Size limits](differential.py)

[Independent calculations](model.py) · [Common checks](check.py) · [Development](screen.py) · [Confirmation](confirm.py)

## What makes a jump possible

On a finite deterministic graph, every walk has a nonrepeating prefix followed by a cycle. When a state is reached twice, the total between those visits is the exact contribution of one complete circuit. A single walk can stop exploring at the first repetition, multiply by the number of full circuits, and add the cost of the remainder. If many starts share paths, rebuilding that information for every walk can be costly.

An alternative precomputes the next destination and total after one, two, four and successively doubled numbers of steps. Combine the levels corresponding to the set bits of each requested length. The [reference](model.py) retains only a single level at a time. This controls memory but builds the next level for every state. Some queries need only a few states. All setup for either method is charged to the same call.

We accept immutable tuples of up to 200,000 states and up to 200,000 queries. State indices start at zero. Departure costs are exact integers from −1,000,000 to 1,000,000 and each step count is between zero and 10¹⁵. Preserve every input query in order. No method may keep an index across calls.

## Fixed comparison

Use 24 general candidates on 24 familiar applications. Each of the following four tests uses one shared graph and its own query batch. The input and the output are immutable, and answers must agree exactly.

| Development set | States | Questions | Maximum steps |
| --- | ---: | ---: | ---: |
| Tiny | 16 | 1 | 8 |
| Single | 2,048 | 1 | 10¹⁵ |
| Medium | 2,048 | 128 | 4,096 |
| Batch | 4,096 | 512 | 10¹⁵ |

On CPython 3.13 use three shuffled blocks per job. Rank by the total of the 96 job medians, breaking ties alphabetically. Select the best two methods from 6,912 calls before reading an additional set of 24 applications. Record a fingerprint for the reserved programs. Use new seeds on familiar applications.

| Confirmation set | States | Questions | Maximum steps |
| --- | ---: | ---: | ---: |
| Short | 24 | 3 | 6 |
| Single | 8,192 | 1 | 10¹⁵ |
| Middle | 4,096 | 64 | 4,096 |
| Large | 4,096 | 128 | 16,384 |
| Batch | 8,192 | 1,024 | 10¹⁵ |

Each query length lies between half the maximum, rounded down, and the maximum. At least one question uses the full length. A and B are the finalists. M is the level-by-level doubling calculation. R explores an orbit separately for every query except in the largest batch, where the reference checks only a sample this way. D uses the original step-by-step loops on short, middle and large jobs. X is a shortcut specific to each familiar application only.

Use five interleaved blocks per job on each interpreter. Reverse both the job and command orders for CPython 3.15 after the first pass on 3.13. There are 11,760 confirmation calls across the two passes. Time one calculation after import and before checking outputs, including all local preparation, given validated input in memory.

For each scale and rival, compare the sums of the 24 job medians and count wins, ties and losses. Report the slowest relative job as well. A consistent gain requires at least a twofold total improvement in both passes and no individual loss larger than 10%. Report familiar and reserved groups separately. Huge theoretical step counts do not measure the speed of an unexecuted loop.

## Reproduction

From a full checkout, use this directory and an empty output folder. The confirmation harness uses the recorded selection rather than a new local ranking.

```sh
out=$(mktemp -d)
python3.13 -IBS -bb check.py --extra
python3.13 -IBS -bb screen.py "$out/development.jsonl" --measure
python3.15 -IBS -bb screen.py measurements/screen.jsonl --inputs
python3.13 -IBS -bb check.py --folder new --extra
python3.13 -IBS -bb confirm.py 1 "$out/one.jsonl"
python3.15 -IBS -bb confirm.py 2 "$out/two.jsonl"
python3.13 -IBS -bb audit.py verify --inputs
python3.13 -IBS -bb differential.py
```
