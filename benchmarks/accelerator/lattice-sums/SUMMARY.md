# Two schedules that switch every tick

A rule that changes at every step looks like a poor candidate for skipping work. Take two pack counts, one equal to the floor of x divided by two and the other equal to the floor of (x − 1) divided by two. The first count leads on even ticks. On odd ticks they tie. Counting the leading ticks by jumping to the next change buys nothing. Counting them by parity works, but that trick depends on knowing the two schedules in advance.

The new [paired calculation](../../../docs/paired.md) takes two independent rates, offsets and positive divisors. Compare the rounded counts and select one of two charges. Either charge can depend on time and the first count, with terms up to degree three. All arithmetic is exact, including rounding down at negative values. The result is one total. A list of individual charges would take time just to write down.

## Look at the gap before rounding

Write U and V for the two straight lines, y and z for their floors. To test y ≤ z, accept the whole region where V ≥ U and reject the region where V ≤ U − 1. The gap is a straight line too, so each of these regions is an interval. The troublesome part is the strip between them. Within that strip z can only be y or y − 1. The example above stays in this strip forever.

Let P be the difference between the two charges. Build a polynomial F whose change from t − 1 to t equals twelve times P evaluated at t, keeping x fixed. The factor twelve clears the fractions in sums of powers through cubes. Subtract F at y − 1 from F at z. On a tie the result is twelve times the extra charge. Otherwise it is zero. Summing this difference across the strip needs just two [fourth-degree totals](quartic/RESULTS.md). Each one takes a single rounded line. This also handles large denominators where constructing a table of repeating positions would cost too much.

A strict comparison uses the same construction after reducing the second schedule by one whole unit. Subtract the strict total from the inclusive one to isolate ties. Reversing which charge is paid lets the same calculations cover all six comparisons without swapping the meaning of the first count.

## What the first answer cost

In the [calculation study](RESULTS.md), we compared 24 implementations with the original construction and shortcuts written for individual applications. The selected version can shift the origin to the beginning of a strip and combine terms before making a fourth-degree call. On 24 further applications at 200,000 positions it took 29 and 32 microseconds on average across the two passes. Ordinary loops took 1,200 and 1,225 times as long. Against the original arithmetic the gains were 1.87× and 1.91×. Specialists still won most of the comparisons.

The [public test](interface/RESULTS.md) included checking all the inputs. With Python already running, the loops took 849 and 758 times as long at 200,000 positions. Starting Python, importing code, reading JSON and printing the answer reduced those ratios to 1.27× to 1.69×. At one million positions the measured launch advantage rose to 2.93× to 4.87×. These ranges cover both versions of Python, with and without prepared bytecode, on one Apple Silicon Mac. Installation was outside the clock and the operating system could retain files in memory.

## When to use it

At eight positions all 24 loops beat the checked call in memory in both passes. When an application already has a specific closed form, keep that as a comparison. This shortcut is most useful when the same program has to accept many pairs of schedules, including ones that disagree at irregular intervals.

The [test set](interface/check.py) includes 14,148 inputs with signed parameters, exact ties, nearly equal rates, long periods and changes of just one unit around a boundary. For the largest schedules we checked against other arithmetic and known totals. We did not time an ordinary loop over a quadrillion ticks or infer its runtime from the smaller tests.
