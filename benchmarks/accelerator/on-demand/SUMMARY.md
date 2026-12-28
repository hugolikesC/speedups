# How much is it worth to skip training?

A program already has a function that produces the correct report. A library can spend time trying several ways to compute it. That might pay when thousands of similar reports will follow. What happens when the caller needs only one? On 20 portable jobs the first-use path finished in about half of one percent of the time spent preparing examples, tuning and answering the same requests. Compared with calling the original functions immediately, the total saving was just 4% to 6%. Both comparisons use the same jobs. They answer different questions.

## Charging for setup

The [experiment](PLAN.md) starts with the application inputs available and a configured accelerator. The library and interpreter have already loaded. The handwritten control calls the existing function. A second method constructs the full calculation, binds that same function as a baseline and calls `jobs.first(job)`. A third constructs an independent calculation, generates four training examples, times alternatives and then serves the held request. Each job contains eight frames. No future work can absorb any of the setup cost.

The first-use method can examine a small sample of the supplied items without calling the application. When the sample is too small or offers few repeats, the existing function can serve the report. That route still pays for the description and the choice. When values repeat and the calculation is suitable, a local table or a native integer call can replace much more work. The [stream guide](../../../docs/streams.md) describes the assumptions behind those choices.

## Small savings against a strong baseline

On CPython 3.13.18 the handwritten functions took 3.54 ms across the 20 portable cases. The first-use path took 3.39 ms, while tuning separately for each case took 690.27 ms. The corresponding sums on 3.15.3 were 3.53, 3.32 and 644.10 ms. Each number sums job medians across six orders. We kept all orders, ran every method in each position and checked every complete answer. The setup and execution components can vary together, so adding their separate medians need not reproduce a total exactly.

Only two of the 20 portable jobs beat the handwritten implementation on each interpreter. Both were label reports. On the ten cases designed to change often, direct calls won every time. Their advantage was enough to make the new method take about 6% longer in total on that half. Skipping calibration is useful even for these cases if the alternative is to tune for one report. An application that already knows its direct function is effective can call it immediately.

## A native option with a different boundary

Twelve jobs were eligible for an additional experiment with the integer extension loaded. The first-use path saved 8.68% in total against the original functions on 3.13 and 15.98% on 3.15. It won four and seven individual jobs respectively. Among the six high-change jobs, it took 10.69% and 8.82% longer overall. A short sample can find real repetition that disappears later. It also cannot reveal how expensive a caller's function will be.

The [full results](RESULTS.md) retain each choice and timing as well as projections for paying the entire cost of building and loading a native extension before a single report. That cost overwhelmed these small jobs. The projection uses a local build on one shared arm64 Mac. The [installed-wheel study](../installed/PLAN.md) measures a different way of loading the extension. Its times should be considered separately.

The most useful benchmark for a new program includes the existing function, the real input distribution and the full reply the user needs. Measure from the earliest step your application repeats. If it creates a fresh interpreter, charge for that too. If it already keeps the library and a program in memory, the cost of constructing them is a separate choice. The [reproduction guide](README.md) shows how to check every recorded answer and route.
