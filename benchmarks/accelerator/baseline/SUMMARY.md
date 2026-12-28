# What if the fastest method is the one you already use?

Suppose a shop builds a shipping report every few seconds. Its existing Python function already knows how to price a cart and produce the right answer. A library can cut the work in its own generic implementation by half and still be slower than that function. The first [stream experiment](../streams/RESULTS.md) made this problem concrete. Handwritten code won 18 of 20 portable jobs on both Python builds. We changed what the planner can learn from.

With `program.streams(baseline=hand)`, the shop supplies its function as the reference. It receives a complete job. The planner checks other methods against its answers on training examples and uses its time to decide which alternatives deserve a try on later jobs. An unfamiliar group goes back to the same function. If the planner chooses it every time, calling it directly avoids paying to make that decision.

## Three calls to the same application

We kept the five earlier applications and generated fresh training and evaluation jobs. Each job contains eight batches. The applications clean labels, price shipments, track restocking, process events or update a dashboard. Every method must return all the answers, including the order of tied positions and the exact JSON bytes where requested. A separate evaluator checks the results. The [plan](PLAN.md) fixed the main comparison before timing.

H calls the existing function directly. O trains a plan with the built-in reference. B trains another with H as its reference. Each plan pays to bind the application, generate training inputs and tune. We trained O first and then repeated with B first. Both orders use the same jobs. After a warm call we tried every order of the three methods on each held job. The [full tables](RESULTS.md) retain each outcome, including those where both alternatives beat B.

## What happened on first use?

H won every comparison that charged for setup and four new jobs, on both Python versions and in both training orders. Take the first portable label run on Python 3.13. H took 1.07 ms for the four jobs. B took 15.82 ms with setup. Even though B recovered some time on the work itself, a caller with only those four jobs would pay almost fifteen times as much.

## What changed with reuse?

Once trained, B used 28.13–35.73% less total time than O across the 20 portable jobs. The more relevant comparison for the shop is H. Against H the saving fell to 7.82–8.61%. B won only three to six individual jobs. Label cleanup accounted for the gain. Its setup would have paid for itself after 49–53 four-job cycles at those costs. The other four portable applications would never have recovered their setup on their own mixes.

We also enabled the optional native integer engine for shipping, restocking and the dashboard. Across those twelve jobs, B saved 13.40–17.60% after setup compared with H. Shipping needed an estimated 125–150 cycles to recover setup. The restocking cases needed an estimated 347–705 four-job cycles. The dashboard repaid it on Python 3.15 but failed to do so on Python 3.13. The smaller panel excludes labels and events, so comparing the two percentages cannot tell us the effect of turning on the compiler.

## When would the whole mix pay?

A [second calculation](POOLED.md) adds up one four-job cycle per application. On the portable mix, saving roughly three tenths of a millisecond each time would take 525–621 repetitions to repay training. The native mix needed 253–336 repetitions with the extension already loaded, or 989–1,239 if the caller built and loaded it once. These are projections from medians on a single arm64 Mac running CPython 3.13.18 and 3.15.3. The two orders are repeated observations on shared synthetic data.

Start with the function you would actually ship. Save a [profile](../../../docs/streams.md) only if representative new jobs justify using it. Keep the direct call for short runs and check the choice again when your traffic changes.
