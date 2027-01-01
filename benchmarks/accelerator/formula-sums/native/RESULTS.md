# Which parts of an arithmetic command can be made cheaper?

[Arithmetic plan](PLAN.md) · [Full expression plan](WHOLE.md) · [Timing limits](RESOLUTION.md) · [Rankings and losses](RANKING.md) · [Verification](audit.py)

We compared 24 ways of carrying out each of three operations. All inputs had to pass an independent check before the time could count. The first pass on the initial examples selected one method per operation, using the smallest sum of per-input medians. We carried all three choices into the complete command. This comparison excludes tokenization, reading files and starting a program.

## What survived different inputs?

- [AA](solvers/poly_AA.go) reads an arithmetic fragment and turns it into ten integer coefficients, with room for one rounded quantity. It tracks which high degrees can still be nonzero. It placed first on the two initial passes and both transfer passes. For the 303 transfer fragments the competing G method took 41.11 and 41.48 µs in total, compared with 36.78 and 37.44 µs for AA.
- [CO](rates/rate_CO.go) selects whole intervals of a cubic price. It locates where a quadratic changes sign, calculates the sum for each interval and keeps the result exact even when a single price exceeds 64 bits. It also placed first in both sets on both passes. On the 96 transfer problems its totals were 6.42 and 6.79 µs, compared with 7.54 and 7.42 µs for BJ.
- [BD](structure/split_BD.go) locates a payment, ranges and comparisons in a list of tokens. It ranked first on both initial passes, then tenth and eleventh on the transfer inputs. It used 13.1% and 13.8% more time there than the fastest method in each pass. This is a small absolute difference of about 1.7 µs across 72 formulas. We kept the initial choice.

## How much can the timer resolve?

Of 314,496 single-call observations, 886 were zero. The smallest nonzero times were 41 and 42 nanoseconds. We retained all readings, including three zero medians. The sums used to choose a method were positive. Individual ratios with a zero denominator have no useful interpretation.

The [additional check](precision/sequence.go) places 64 invocations in each timed interval, with fresh copies of the required inputs. Results are stored for validation after the clock stops. This gives 20,127,744 more checked invocations and no zero-duration samples. AA and CO kept first place on both transfer passes. BD placed ninth in both and took 10.8% and 7.4% more time than the quickest alternatives. The processor can reuse hot data in this test. Treat it as a check on timing resolution.

## What the tests cover

The first two [sets of formulas](../RESULTS.md) each supply 72 full expressions. Their payment and condition fragments supply 297 and 303 polynomial inputs. Separate [expression checks](expressions.py) cover 7,133 valid and invalid fragments, preserving coefficient limits after cancellation and the identity of a repeated floor. The [structural model](segments.py) adds 6,654 variations, including incomplete formulas and unexpected operators.

For switching charges, the [reference](prices.py) uses arbitrary-precision Python integers to isolate intervals around the real roots and evaluate the sum from exact prefix formulas. A separate direct loop checks cases through length 250. Besides the two timed mixes of 96 examples, we tested 4,520 boundary cases. All 72 proposed functions passed their respective checks. Successful checks establish agreement on these inputs only.

## Repeat the comparison

From this directory, use Python 3.10 or later with assertions enabled and Go 1.23 or later. The measurements used Go 1.27.5 on an Apple Silicon Mac with one Go execution thread for the runner. The first command verifies saved records. The second checks the three selected sources. The rest write separate runs.

~~~sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb selection.py verify
for part in poly rate split; do
  python3 -IBS -bb measure.py build "$part" out
  python3 -IBS -bb measure.py record "$part" out --dest new-times
  python3 -IBS -bb measure.py build "$part" out --series
  python3 -IBS -bb measure.py record "$part" out --series --dest new-series
done
~~~
