# How much of a first answer travels with the code?

A program can look quick because it skips work, because it loads quickly, or because the other program has to start a larger runtime. We repeated three experiments on Debian 13 for ARM64. We kept the programs, inputs, method order, clocks and decision rules. In every recorded position the two systems agreed on the answer. Where the command reported work, they agreed on the number of steps executed and skipped. They disagreed about which method saved more time.

## Ten simulations

StepRun reads an integer rule and turns it into native code on the first request. StepFast first spends a small budget looking for an exact cycle or a short description of many updates. It checks the arithmetic and branch decisions over the proposed interval. When the search stops it can hand the state to the compiler and continue. Neither receives a stored answer or a compiled version of this rule.

The main question was whether the extra search paid for itself on ten programs at one million steps. We asked for the earlier command to take over 1.10 times as long in total on each of two passes. On the Mac its ratios were 1.044 and 1.147. On Debian they were 1.330 and 1.399. The decision changed. Seven programs won twice in the guest. Against the better of two Python commands selected independently per job, all ten won twice and six exceeded tenfold twice. The Python commands took 17.12 and 17.61 times as long in total.

At ten million steps we saw the opposite change against a dedicated C executable built in advance for each problem. Six of the ten programs beat unchecked C twice on each platform. On the Mac the C times added up to 17–22% more. On Debian they added up to 2–4% less. A single difficult case matters. Following the inside edge of a circular tile mosaic took StepFast up to 3.38 times the C time and 4.78 times the better Python time.

The weekly ice cream example illustrates why the wins can be so large. To count changing pairs over ten million days, StepFast ran 38 individual days and proved the other 9,999,962. The weekly pattern and the change in the rate both matter. Simply multiplying the first week would give a wrong total.

## Two ways to call one library

The direct CPython extension and the older ctypes wrapper use the same compiled library. We tried them on 54 programs. For eight updates the earlier route took 2.76–2.87 milliseconds to import the interface and return an answer. The extension took 0.183–0.190 milliseconds. All 54 exceeded tenfold twice on this clock. Start the clock at process launch and wait for exit, and the ratio falls to 1.70–1.72. Start with a Python function already loaded and it wins every eight-step calculation.

At a million updates the direct route still saved 36–38% from import through answer. Once loaded, the two calculations were within about 2% in total. This is useful when deciding where to work on a short-lived tool. A repeated call inside an existing process would miss most of the saving.

## Twelve ordinary loops

A separate translator reads a restricted Python function with a for loop. At one million iterations every one of the twelve original Python commands lost twice to the translator on both systems. On Debian the originals took 9.03 and 9.65 times as long. Allow a hand-written solution to replace each original, and only five repeated wins remain. At eight iterations all twelve originals won on Debian. The price of translating a file can be larger than the whole calculation.

## Scope

The guest had two virtual CPUs and 2 GiB of memory on the same Apple Silicon Mac. Virtualization, scheduling, storage, C compiler and Python version all changed together. Rust and the original programs stayed fixed. Each pass used fresh processes with installed tools. Filesystem caches could be warm. The 9,216 observation positions per platform include repeats and several methods per job.

[Read the matched comparisons and reproduce the checks](RESULTS.md).
