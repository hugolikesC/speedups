# Twenty-four programs and no shortcuts

Suppose a set of open bins gets a little longer, wider and taller at every step. How much material goes into all the bins together? One [straightforward program](applications/G/workload.py) works out the volume of each solid block, subtracts the hollow part and adds what remains. Three dimensions change at once. To solve the same problem with far less arithmetic, subtract the two expressions before putting in the dimensions. Their cubic terms cancel. The thickness of the walls multiplies a quadratic expression, and a quadratic has a short formula for its sum. The [specialist](specialists/G/specialist.py) finishes with one exact division.

This is a useful problem for a first-call accelerator. The program is short, the numbers are ordinary integers and a large amount of work can disappear. Yet the public wrapper in version 0.37 ran the whole loop. It also ran the original function on every other problem in this [set of 24](applications). So did version 0.36. That is the central result of this experiment.

## Why try another set?

In the [preceding comparison](../routes/RESULTS.md) the wrapper recognised 47 of 48 long examples. The examples were written around four kinds of calculation. The authors knew what form the program was meant to take. This time the source of the wrapper was fixed and the writers had problems to solve in their own way. Some subjects were deliberately close to the library. Some involved data structures, choices or text. The 24 are a designed challenge. They give no reliable estimate of the fraction of all Python programs that could be accelerated.

## What did trying cost?

With imports ready and the smaller size set to 64, a fresh attempt added an average of 53 to 73 microseconds per program. On the larger setting of 100,000 the aggregate ratios ranged from 0.93 to 1.02. A few timings favoured trying the wrapper even though it always called the same underlying function. That illustrates why a timing alone cannot tell us whether a shortcut ran. The [tables](TABLES.md) show both the times and the decisions. Each ratio uses the sums of 24 medians on each pass. Every median comes from three shuffled measurements per job.

For comparison a second group wrote a [specialist for each problem](specialists). At 100,000 the original functions took 2.57 to 2.79 times as long in a running interpreter. The specialists won 21 to 23 of the 24 comparisons per pass. That left real losses. One [housing calculation](applications/CO/workload.py) counts a triangle of lots and subtracts the number of parks using the length of a range. It already takes very little time. Its replacement lost on both passes on both interpreters.

Starting Python each time reduced the advantage. With an empty bytecode directory the original programs took 1.11 to 1.13 times as long as the specialists at the larger size. With prepared bytecode the range was 1.15 to 1.23. The ordinary modules carry their input generators and small checks, sometimes with extra imports. The specialist modules can leave those out. The launch comparison includes that difference as well as the input, calculation, output and exit. At 64 neither launch condition cleared the required ten percent ratio advantage on both passes.

## What to do with a miss

The specialists show where to look for useful algebra. They also cost somebody time to write, which the comparison leaves out. A wrapper earns its place only when it can recognise a useful calculation safely and save enough work to pay for reading the function and checking the data. For a small call, going straight to the original is often the easiest saving.

The [full report](RESULTS.md) includes the method and reproducible checks. Measurements covered 4,608 fresh launches and 2,304 calls in running interpreters on an Apple Silicon Mac with CPython 3.13 and 3.15. The problems that suggested changes now belong to the development set. The next version needs fresh examples of its own.
