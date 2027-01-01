# Which tool helps on the first run?

Start with the work you already have. A single pending request, a full batch and an expression in a running Python program have different costs. These tools work without saved answers or training runs.

| Work available now | Try first | Main limit |
| --- | --- | --- |
| One short command in a fresh Python process on macOS | [Direct Launch](../benchmarks/accelerator/direct-launch/README.md) | A trusted executable with null input and modest output. The gain shrinks when the standard launcher is already imported. |
| A supported integer loop, state update or expanded byte stream | [FirstStep 0.3.0](../benchmarks/accelerator/guarded-steps/firststep/patchwork/USAGE.md) | Check the language limits first. A native program or an existing formula can already be faster. |
| A list of terms and local files | [Speedfind](../benchmarks/accelerator/first-search/command/stream/RELEASE.md) | Exact byte matches. The largest memory gain came from dense output. A single term gives little work to share. |
| One supported job in a file | [Speedups First](https://github.com/hugolikesC/speedups/releases/tag/first-v1.0.0) | One combined program covers four kinds of calculation. An existing dedicated Go command is competitive. |
| One or more piecewise integer formulas | [Speedups Curve](https://github.com/hugolikesC/speedups/releases/tag/curve-v1.1.0) | Up to 128 requests in the supported grammar with exact integer operations. |
| Several independent jobs ready together | [Speedups Packet](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.3.0) | Up to 128 requests. Waiting for the next request can erase a saving. |
| Long runs of an integer rule with repeated patterns | [StepFast](../benchmarks/accelerator/guarded-steps/first-process/native/hybrid/RESULTS.md) | The engine can skip proven intervals or compile the remaining ticks. For small counts in a running Python process, direct arithmetic is often cheaper. |
| A new file with a small state updated repeatedly | [StepRun](../benchmarks/accelerator/guarded-steps/first-process/native/RESULTS.md) | Requires the integer rule language and signed 64-bit intermediates. Compare a known shortcut and an already compiled loop. |
| One pure integer function using a range loop | [Instant Loop](../benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/ordinary/README.md) | On twelve new long loops the first command won against the original functions. For short loops and good formulas keep the direct call. |
| An existing integer loop in a Python file | [Loop wrapper](loops.md) | Check `loop_method`. The [coverage tests](../benchmarks/accelerator/ordinary-loops/routes/RESULTS.md) show how a different way of writing the same arithmetic can lose a shortcut. Tiny workloads pay for analysis even when the plain loop runs. |
| A changing formula or a list of intervals in Python | [Python 0.44.0](first-install.md) | Parsing and validating a short formula can cost more than the loop. |
| A fixed formula with a known exact shortcut | Keep the tailored formula as a control | Code that already knows the thresholds can skip general checks and planning. |

For a Python function, try the smallest realistic example first. If a loop has already been reduced to a formula, call it directly. At size 200,000 the [first study of power sums](../benchmarks/accelerator/ordinary-loops/power-sums/RESULTS.md) saw ratios of 37.76–62.62× against ordinary loops with imports ready. With empty bytecode from launch to exit the range was 0.99–1.08×. Version 0.42 [cuts some of that setup](../benchmarks/accelerator/ordinary-loops/plain-sums/RESULTS.md) when coordinates are large. In [24 more varied programs](../benchmarks/accelerator/ordinary-loops/plain-sums/transfer/RESULTS.md), the wrapper found no shortcut. Measure the part of the call you actually have to wait for.

If one large integer is a price and another is a count, see the [short-count example](loops.md#a-short-loop-with-a-large-price). For tiny jobs, direct Python still took the least time. Measure through process exit if the program normally starts once per request.

If the code uses `range(start, start + count)`, see the [start and length example](loops.md#a-starting-position-and-a-length). Try the original on a manageable case before using `loop_method` with the intended arguments. A decline runs the entire original function.

[Packet 1.3 examples](../benchmarks/accelerator/formula-sums/native/command/RELEASE.md) include a formula for a changing charge, whole boxes, a schedule comparison and a grid. The command reads the expression every time. Use a tailored function for a fixed question if it is already faster in your application.

## Which part of a first request is slow?

- **Loading a tool for a single command.** If your Python program has yet to import `subprocess`, the [24-command comparison](../benchmarks/accelerator/direct-launch/RESULTS.md) found first answers 1.60× to 2.02× faster in total. Starting the parent interpreter and collecting its output narrowed the range to 1.21× to 1.27×. With `subprocess` already present in Python 3.15, whole-process gains fell to about 1.3%. Keep the standard API for interactive input, timeouts and streaming.
- **Applying an update to each byte.** When the input contains repeating stretches separated by changes, [FirstStep](../benchmarks/accelerator/guarded-steps/firststep/patchwork/README.md) checks whether it can advance several stretches in a single request. On eight previously unseen synthetic input types crossed with twelve known programs, [60 of 96 comparisons](../benchmarks/accelerator/guarded-steps/firststep/patchwork/OVERLAP.md) exceeded 10× against the quicker of two ready Python functions on both turns under both operating systems. Only 12 standalone comparisons beat dedicated unchecked C across all four conditions. Both systems used one physical Mac.
- **An existing implementation already does most of this.** Compare against that implementation. A [smaller import](../benchmarks/accelerator/guarded-steps/firststep/loading/RESULTS.md) saved time on most individual requests and lost total time across the entire set. A [larger region limit](../benchmarks/accelerator/guarded-steps/firststep/patchwork/CAPACITY.md) recovered skipped updates but sometimes made the answer slower.

The [same four jobs](../benchmarks/accelerator/direct-launch/THREE.md) favor different entry points depending on the caller. Use the module inside a running Python application. Starting the command directly took about a third of the time of launching a new Python interpreter just to use the module.

The [combined example](../benchmarks/accelerator/direct-launch/combined.py) exercises the two Mac downloads and checks an independent calculation. The speed ratios measure different work. Multiplying them cannot predict the time of the combined example.

## How often is the larger job worth it?

In the [384-case comparison](../benchmarks/accelerator/ordinary-loops/single-count/corrected/MIX.md), each first request had size 8 or 4,096. At 30% large requests with imports ready, direct Python took 1.038–1.437 times as long as 0.44 across four passes. In the 31 programs also timed from launch, direct Python had the lower total at both sizes on every pass. The [offline chart](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.3.0/First-answer-mix.html) lets you change the mix and compare the same cases at each boundary. These projections use two measured sizes and equal case weights. Measure your own program before choosing a wrapper.

## One file

First covers table sums, nested ranges, repeating updates and weighted walks. Run one of the [included examples](../benchmarks/accelerator/first-command/RELEASE.md) from its extracted folder.

```sh
./speedups-first sum "$(cat examples/orders.txt)" examples/orders.json
```

The answer is 56. On [72 jobs measured from launch to exit](../benchmarks/accelerator/first-command/RESULTS.md), the installed Python 0.27.0 accelerator took 4.29 and 3.85 times as long overall. The four original Go commands took about 1% and 2% less time than First in total. The combined executable saves disk space and gives one entry point.

## One rate formula in a file

[Speedups Curve](https://github.com/hugolikesC/speedups/releases/tag/curve-v1.1.0) takes a JSON file describing a length and a formula. It can handle additions, products and rates that change at integer or quadratic thresholds. Run the [order example](../benchmarks/accelerator/first-command/fast-curve/RELEASE.md) from the extracted directory.

```sh
./speedups-curve examples/orders.json
```

The answer is 140. In the original 1.0 study on [96 jobs measured from launch](../benchmarks/accelerator/piecewise/command/RESULTS.md), the checked Python command took 3.99 and 3.41 times as long overall. This includes interpreter startup. [Tailored Go formulas](../benchmarks/accelerator/piecewise/command/native/RESULTS.md) finished slightly faster than Curve overall. If your Python program is already running, use the [library](conditional.md) as the control before introducing another process.

In 1.1, use `./speedups-curve --batch examples/together.jsonl` for formulas that are ready together. With 32 formulas per file, [one batch](../benchmarks/accelerator/first-command/fast-curve/RESULTS.md) took 8.66 to 10.77 milliseconds on average, compared with 266 to 283 milliseconds for separate 1.0 commands. A single process still takes about eight milliseconds. Launching from a newly copied path took longer. For an existing Go application, [use the library directly](../benchmarks/accelerator/first-command/curve/README.md).

## Several files ready at the same time

Packet accepts a file with one JSON request per line. It emits one answer per line, in order, after all requests succeed. In the [example folder](../benchmarks/accelerator/first-command/expanded/RELEASE.md), run

```sh
./speedups-packet examples/mixed.jsonl
```

Packet 1.2 adds grid and paired schedule jobs. The Python shortcuts took [3.77× to 7.07× as long for large grids and 3.94× to 7.07× for million-term schedule comparisons](../benchmarks/accelerator/first-command/expanded/RESULTS.md) when each ran as a new process. Against 1.1, single requests were 12.56% slower on the first pass and 0.93% faster on the second. Batches of 32 were 12.21% faster and 8.98% slower. In [3,456 more launches with balanced order](../benchmarks/accelerator/first-command/expanded/repeat/RESULTS.md), both types were within 2% of 1.1 in aggregate. Individual inputs could still take longer.

In the [six-operation study](../benchmarks/accelerator/first-command/combined/RESULTS.md), a batch of 32 requests including long formulas took 9.73 and 9.31 milliseconds from launch through exit. Starting two grouped commands concurrently took 12.66 and 12.16 milliseconds. A single Python interpreter handling all requests took 52.74 and 43.75 milliseconds. On single requests from the original four operations, Packet 1.0 usually finished faster.

The [original four-operation study](../benchmarks/accelerator/first-command/packets/RESULTS.md) measured 32 serial Go launches against a single packet. The separate commands took about 307 milliseconds in total. One packet took about 10 milliseconds. The larger ratio applies to callers still starting an individual process for every job.

All three command downloads target macOS 13 or later on Apple Silicon. The included binaries have ad hoc signatures and no Apple notarization. The release guides cover file verification and source builds.

## Data already in a Python program

For [whole units such as boxes](rounded.md), one rounded quantity can drive an exact cubic charge. On 24 examples at 200,000 positions the loops took [240 and 296 times as long](../benchmarks/accelerator/rounded/interface/RESULTS.md) as the checked formula inside Python. When each job paid for a fresh Python launch without saved bytecode, the ratios were 1.13 and 1.17. For eight positions the formula reader lost every comparison. Use typed coefficients when they are easy to obtain.

For a [formula with changing rates](conditional.md), a controlled reader can find the indices where a price changes and sum the ranges between them. At 200,000 positions, ordinary Python loops took [512 and 658 times as long](../benchmarks/accelerator/conditional-sums/RESULTS.md) as reading, checking and computing the total. At eight positions the loop used only 4% to 5% of that time. Tailored mathematical formulas won even at 200,000.

For a [histogram of concurrent loads](../benchmarks/accelerator/event-load/RESULTS.md), count the time between event boundaries. With 1,024 events and 200,000 ticks the dense application controls took 20.87 and 22.61 times as long as the selected calculation. An alternative that sorted endpoints took just 1.42 and 1.57 times as long. This comparison excludes validation and imports.

Use [one formula](formula.md) to choose among four ways to calculate a sum. On the middle mix, ordinary loops took [1.24× to 1.72× as long from launch](../benchmarks/accelerator/formula-sums/interface/RESULTS.md). The large mix reached 2.59× to 4.79×. For a handful of terms, keep a simple loop.

Use [grid totals](grid.md) for a pair of integer choices subject to linear limits. On 24 grids of 100,000 × 120,000, column arithmetic took [2.83× to 4.85× as long](../benchmarks/accelerator/grid-totals/interface/RESULTS.md) including process launch. The smaller examples did not meet the launch rule against that control.

Use [paired schedules](paired.md) when a comparison of two rounded amounts selects the charge. Across 24 other applications at 200,000 positions, the loop took [1.27× to 1.69× as long](../benchmarks/accelerator/lattice-sums/interface/RESULTS.md) from launch. Short runs favored the loop.

Use [tiered charges](tiered.md) if the rate changes with the position or the rounded amount. Across 24 applications at a million positions, the loop took [2.37× to 3.78× as long](../benchmarks/accelerator/blended/interface/RESULTS.md) at launch. Tiny inputs favored the loop.

## One state updated many times

For a trusted integer step with a long regular trajectory, see [the checked block example](../benchmarks/accelerator/guarded-steps/PROOF.md). It attempts to prove the next stretch of states from the current call. In [24 independent examples](../benchmarks/accelerator/guarded-steps/RESULTS.md), the shared engine gained about 14–15% in throughput over a literal million-step loop from a new process. The independent solutions were faster overall. Keep a known direct formula when you have one.

## Why a large loop result can shrink at launch

The experimental [two-rate shortcut](../benchmarks/accelerator/piecewise/overlap/README.md) beat the 0.28.0 function by 1.718 and 1.695 times at 200,000 positions in a running interpreter. In [1,152 fresh launches](../benchmarks/accelerator/piecewise/overlap/LAUNCH.md) the released function was slightly ahead in total at both lengths. The new method still beat each long direct loop, but the overall advantage was only 1.28 and 1.23 times. Starting Python and loading the code cost far more than the microseconds saved on the calculation. For a single Python launch, the released function remains the better starting point. Curve avoids starting Python altogether.

## How to test a different application

1. Pick the fastest correct alternative you would actually deploy. Require the same answer and error handling.
2. Measure from the moment the input is available until the caller receives the output. Include queueing, imports and conversion when your application pays for them.
3. Test short and long cases in shuffled order, then reverse the order. Keep losses as well as wins.
4. Compare totals over the same mix. A tenfold improvement inside a step that takes 1% of elapsed time can save at most 0.9% overall.

These results come from one Apple Silicon Mac. Timings exclude builds and installation. Launch tests include reading prepared files, which the operating system may have cached. Python function tests use a running interpreter. The [study index](../benchmarks/accelerator/INDEX.md) links to each comparison and its data.
