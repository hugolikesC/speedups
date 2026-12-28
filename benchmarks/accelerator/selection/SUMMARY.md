# When can a faster choice repay its training?

A library can save a lot of work on the second version of a document and still lose on a directory of unrelated files. A useful selector has to decide which kind of work is arriving. It also has to earn back every trial it ran to learn the choice. We measured both costs on 99 [example applications](../recipes/README.md). Each author supplied a plain implementation and one using the accelerator. We timed complete answers, including setup inside each job.

## One decision per application

We trained on two seeds, with one job containing local changes and one with heavy turnover from each seed. We then used two other seeds for four held jobs per application. No measured test time could change a decision. A candidate had to agree on every answer, save at least 10% in total on the training examples and take at most 20% longer on any one of them. The [plan](PLAN.md) fixes the rules and input identities.

The [results](RESULTS.md) show how costly a poor default can be. Running the integrated examples unconditionally took 945 ms against 503 ms for plain Python on CPython 3.13. On 3.15 those totals were 880 and 456 ms. With a single learned choice per application the totals fell to 469 and 432 ms. That saved 6.8% and 5.3% of reference time after training. The selector chose the integrated method for just 20 of 396 calls on 3.13 and 16 on 3.15. Most work stayed on the original function.

Those totals hide losses. Including dispatch, the learned policy was slower on 227 calls on 3.13 and 208 on 3.15. When all the inputs turned over, even its summed times were slightly worse than the reference. A few large savings outweighed many small costs in the combined mix. We used the sum of job medians to estimate elapsed time for a fixed workload. The equally weighted geometric mean gives a smaller advantage.

## Include the cost of training

Preparing the samples, fitting the choice and releasing the examples took 8.79 seconds across the 99 applications on 3.13 and 8.052 seconds on 3.15. Training cost much more than the first round of four held jobs per application. Even after 100 such cycles the modeled total remained higher than plain execution. At the measured rates, the combined workload would need 258 and 331 cycles respectively to repay training. In 53 and 54 individual applications there was no estimated payback at all.

We also tried a shared rule comparing a few positions in the first and last frames. It split examples into groups and learned a separate choice for each. Its inspection cost was inside each timed call. This reduced the estimated pooled payback to 200 and 259 cycles. Yet more applications lost individually. A rule that earns its keep for a busy service can still waste time for a single customer.

## What a developer can add

A [second experiment](../locality/RESULTS.md) used a tiny grouping function written for each application. It used different seeds and only two jobs per cycle, so the cycle counts are not directly comparable. After calibration, summed time fell from 248 to 207 ms and from 225 to 191 ms. Most of that saving came from local changes. The original function won all 99 first-cycle comparisons on each build once we charged for training.

If you have production examples, hold some back and include changes that defeat reuse. Measure the entire call. Divide setup time by the saving on the actual mix. A nonpositive saving is a reason to keep the original path. When many processes do the same work, a [saved profile](../../../docs/tuning.md) can avoid paying for the same calibration on every launch. Check a saved choice again after changing hardware, code or traffic. Give the revised plan a new revision label so an obsolete choice cannot be loaded by mistake.

These examples share known generators. Both builds ran on one arm64 Mac. Replaying the recordings checks decisions, schedules and complete answers. It cannot reproduce noise or predict the cost of a new workload.
