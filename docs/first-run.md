# Which tool helps on the first run?

Start with the work you already have. A single pending request, a full batch and an expression in a running Python program have different costs. All three paths below work without saved answers or training runs.

| Work available now | Try first | Main limit |
| --- | --- | --- |
| One supported job in a file | [Speedups First](https://github.com/hugolikesC/speedups/releases/tag/first-v1.0.0) | One combined program covers four kinds of calculation. An existing dedicated Go command is competitive. |
| Several independent jobs ready together | [Speedups Packet](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.0.0) | Up to 128 requests. Waiting for the next request can erase a saving. |
| A changing formula or a list of intervals in Python | [Python 0.28.0](first-install.md) | Parsing and validating a short formula can cost more than the loop. |
| A fixed formula with a known exact shortcut | Keep the tailored formula as a control | Code that already knows the thresholds can skip general checks and planning. |

## One file

First covers table sums, nested ranges, repeating updates and weighted walks. Run one of the [included examples](../benchmarks/accelerator/first-command/RELEASE.md) from its extracted folder.

```sh
./speedups-first sum "$(cat examples/orders.txt)" examples/orders.json
```

The answer is 56. On [72 jobs measured from launch to exit](../benchmarks/accelerator/first-command/RESULTS.md), the installed Python 0.27.0 accelerator took 4.29 and 3.85 times as long overall. The four original Go commands took about 1% and 2% less time than First in total. The combined executable saves disk space and gives one entry point.

## Several files ready at the same time

Packet accepts a file with one JSON request per line. It emits one answer per line, in order, after all requests succeed. In the [example folder](../benchmarks/accelerator/first-command/packets/RELEASE.md), run

```sh
./speedups-packet examples/mixed.jsonl
```

In the [launch study](../benchmarks/accelerator/first-command/packets/RESULTS.md), 32 serial Go launches took about 307 milliseconds per batch. One Packet launch took about 10 milliseconds. Running eight requests together saved a factor of 7.79 and 7.50. At one request Packet lost 8 and 11 of 24 comparisons. A single Python process handling all 32 already gets the benefit of batching. Against that version of the installed package Packet won by 5.24 and 4.69 times.

Both downloads target macOS 13 or later on Apple Silicon. The included binaries have ad hoc signatures and no Apple notarization. The release guides cover file verification and source builds.

## Data already in a Python program

For a [formula with changing rates](conditional.md), a controlled reader can find the indices where a price changes and sum the ranges between them. At 200,000 positions, ordinary Python loops took [512 and 658 times as long](../benchmarks/accelerator/conditional-sums/RESULTS.md) as reading, checking and computing the total. At eight positions the loop used only 4% to 5% of that time. Tailored mathematical formulas won even at 200,000.

For a [histogram of concurrent loads](../benchmarks/accelerator/event-load/RESULTS.md), count the time between event boundaries. With 1,024 events and 200,000 ticks the dense application controls took 20.87 and 22.61 times as long as the selected calculation. An alternative that sorted endpoints took just 1.42 and 1.57 times as long. This comparison excludes validation and imports.

## Why a large loop result can shrink at launch

The experimental [two-rate shortcut](../benchmarks/accelerator/piecewise/overlap/README.md) beat the 0.28.0 function by 1.718 and 1.695 times at 200,000 positions in a running interpreter. In [1,152 fresh launches](../benchmarks/accelerator/piecewise/overlap/LAUNCH.md) the released function was slightly ahead in total at both lengths. The new method still beat each long direct loop, but the overall advantage was only 1.28 and 1.23 times. Starting Python and loading the code cost far more than the microseconds saved on the calculation. Keep the released function for a single launch.

## How to test a different application

1. Pick the fastest correct alternative you would actually deploy. Require the same answer and error handling.
2. Measure from the moment the input is available until the caller receives the output. Include queueing, imports and conversion when your application pays for them.
3. Test short and long cases in shuffled order, then reverse the order. Keep losses as well as wins.
4. Compare totals over the same mix. A tenfold improvement inside a step that takes 1% of elapsed time can save at most 0.9% overall.

These results come from one Apple Silicon Mac. Timings exclude builds and installation. Launch tests include reading prepared files, which the operating system may have cached. Python function tests use a running interpreter. The [study index](../benchmarks/accelerator/INDEX.md) links to each comparison and its data.
