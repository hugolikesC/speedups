# One calculation, several ways to run it

An order report might need a stock lookup, conversion from units to cartons, a stable ranking and a JSON reply. Each stage can take advantage of repetition. The cheapest way to handle all four together depends on what changes, how often the report runs and what the application already knows.

The [stream planner](../../../docs/streams.md) takes one calculation. It can recompute every position or reuse results and field dependencies through the configured accelerator. Declaring plain integer inputs, fields and results enables a specialized loop. Supplying a complete range of valid IDs allows a table. Neither guarantee can safely be inferred from seeing a few examples. When a job ends, all of its working state can go away. The next job starts at the captured fields.

## Five applications

We [registered](PLAN.md) label cleanup, shipping fees, restock ranking, device events and a JSON dashboard. Every job had eight frames. A common rule compared five positions of the first and last frames. It could separate many local edits from jobs with rapid turnover. It missed a local restock training job. We kept that mistake. An application that must return the first answer before the final frame arrives would need a different rule.

Each task had four training jobs. After choosing a method for each group we tested on two other seeds, with local and high turnover jobs from each seed. An independent evaluator checked all the answers, including the exact output bytes. The [measurements](RESULTS.md) charge for the choice on each call. Setup includes binding a program, generating the examples and running the trials.

On CPython 3.13, the default portable program took 8.587 ms summed over the 20 held job medians. After training, the selected paths took 5.020 ms. The corresponding times were 7.803 and 4.405 ms on 3.15. The planner won 20 of 20 and 18 of 20 comparisons. It even beat the summed times for the fastest single package method per application chosen after seeing the test data. Different groups can benefit from different methods.

## The comparison that changed the interface

The handwritten implementations took only 3.523 and 3.495 ms. They beat the planner on 18 of 20 jobs on both builds. They can assume the application input is valid, inline arithmetic and use standard tools directly. The general library checks data, invokes callbacks and manages its state. Choosing a better library method can recover some of that overhead while leaving the original function ahead.

Three tasks could also use the native integer engine. Their selected methods beat the default configured plan on all twelve held jobs on both builds. Against handwritten Python the selector won four jobs on 3.13 and six on 3.15. It took more total time on both. Consider shipping charges. The integer implementation helped on local updates, yet a simple price calculation stayed much cheaper when all the rates changed.

The original function won every first cycle after charging for setup. In the portable study only label cleanup saved enough on repeated calls to project a payback. The estimates were 91 and 85 four-job cycles respectively. They assume a constant workload. Native compilation and loading have separate costs. These synthetic streams ran on two regular CPython builds on a single arm64 Mac. A different machine or customer mix can change the result.

In this experiment, the handwritten code was outside the choice. We added `baseline=` to [the public interface](../../../docs/streams.md#compare-against-a-function-you-already-use) afterward. An existing function can now set the cost and correctness threshold for the alternatives and handle unfamiliar groups. For a quick check, compare against code you would actually deploy, save some jobs for evaluation and keep training out of short one-off requests. A fast first answer matters as much as a good sustained rate. Run the new command-line example with `python3 -m speedups plan`.
