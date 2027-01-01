# Which number tells us how long the loop runs?

An invoice calculation might have a unit price of ten billion and a count of eight. Should a speedup library read and analyse the source before adding eight terms? That decision alone can cost far more than doing the work. Our [earlier test](../small-spans/RESULTS.md) could recognise short distances between large addresses. It barely helped on a wider mix. Most of the time still going into analysis came from a simpler spelling, `range(n)`.

## One count

The new test runs after the existing cheap check. If that already settled the question, the extra code stays out of the way. Otherwise the engine can look for a familiar start to a loop. It recognises three ways to initialise a running total and optional local state. It checks that the range takes one positional parameter and that the setup has not assigned to that parameter.

When this argument is an ordinary integer at most 384, the engine can call the function immediately. A negative count means the loop is empty. Uncertainty sends the job to the old reader. Only that reader can approve an arithmetic replacement. The new check never skips a single iteration itself.

## A failure worth keeping

The [first trial](ORIGINAL.md) reached both of our timing targets. Then an existing test disabled a marker the engine uses to recognise loop instructions. The check had built its templates while the marker was present. When the marker disappeared it tried to count a missing value and raised an exception.

We dropped that version, added a check for the missing marker at the time of the call and [repeated the comparison](corrected/PLAN.md). Both sets of observations remain available. The repeat uses the same programs, seeds and order so we can check the correction. It gives no new independent sample.

## What the corrected code bought

The [main comparison](corrected/TABLES.md) included 192 development programs, 120 additional programs and 72 cases with other kinds of bounds. The last group includes the same endpoint programs at two origins. We measured two input seeds on two Python versions on one Mac. First calls in the same process started with imports ready, a fresh engine and no saved plan.

Across all 384 cases at size eight, the release took 1.40–1.49 times as long as the trial. The new decision saved 48–52 trips to the planner per pass. Those calls made the difference. The check won only 132–189 individual comparisons. A small number of large savings can outweigh many small costs.

On the calls that changed paths, the old wrapper took 266.44–297.05 microseconds per answer. The new wrapper took just 4.82–4.94. These figures describe a subset picked after the run.

At size 4,096 the new check made no early decisions. Both engines took the same 308–309 arithmetic shortcuts per pass. The trial added 0.53–1.38 µs per answer on average. The shortcuts on long jobs come from preceding work on integer sums and other exact calculations.

The [31 launch programs](corrected/SUBSET.md) deliberately concentrated the opportunity. We chose them because the previous test missed this shape. With an empty bytecode directory, the mean saving at size eight was 1.93–4.03 milliseconds per job. With prepared bytecode it was 0.89–1.86 milliseconds. Neither result reached the target of a factor above 1.10 on every pass. Each clock included starting Python, reading the input, writing the answer and exiting.

## What to use

Direct Python needed about one microsecond on the small mix. Even after the improvement, the wrapper needed dozens. If every request is small, just call the function. When the same operation can span eight or eight billion positions, the count test makes the cheap end of that choice less expensive. Before trying a very large input, check what the library would do. A declined shortcut still runs the original loop from beginning to end.

[Measurements and reproduction](RESULTS.md) · [Plan](PLAN.md) · [Corrected helper](corrected/count.py)
