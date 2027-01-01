# Can one sum choose its own shortcut?

A developer may already know the formula as a short loop. Rewriting it in terms of a coefficient tuple, a comparison and a list of constraints adds work. This study asks how much of the saving survives when the caller supplies only an expression and short integer inputs. The expression is treated as data. The reader never runs the supplied text.

## Four routes

| Expression | Arithmetic after reading |
| --- | --- |
| A cubic charge for orders that pass a quadratic condition | Sum a polynomial on a few integer intervals |
| A whole number of packs at a changing price | Sum a cubic with one rounded quantity |
| A charge chosen by comparing two schedules | Sum two independent rounded lines on a narrow strip |
| A cubic across a rectangle with linear constraints | Integrate along the active edges |

Each [initial application](applications) and [additional application](transfer) has an ordinary Python loop, along with an expression and parameters. There are six examples per route in each group. The [reference reader](reader.py) uses Python's syntax tree and bounded polynomial operations. Each application supplies a plain dictionary of integer inputs. A named offset can be negative. Floor division uses a positive denominator. A grid can include strict bounds and exact equality. A one-dimensional comparison can have two different charges.

A reader that finds a shortcut returns one of the four arithmetic requests. It can also decline an expression. On a decline the reference reader handles it from the beginning. Candidate readers receive the same checked, space-trimmed string and checked plain parameters. Time the whole reading path including the common parameter checks and any fallback. Include the original reader on its own as a control. Do not reuse a plan between measurements.

## Tests before selecting a reader

1. Check the structured request against an independent interpretation of the arithmetic on small inputs. Compare with each application's direct loop. Include [144 separate examples](cases) with known answers, negative rounding, narrow strips and isolated exceptions.
2. Check each of 24 candidates against the reference across the application corpus, structural variations and other arithmetic inputs. Reject a candidate if it changes a parameter, raises unexpectedly, accepts an expression the reference declines or returns a different request. Track declines separately. Do not use timing to rescue a failed reader.
3. Use three seeds per application beginning at 2436001 for the first set and 9142043 for the second, adding 100 times the seed index and the zero-based application index. Take n = 200,000 in one dimension and use a grid of 640 × 480 in two dimensions. Time seven shuffled blocks on CPython 3.13 and reverse job and method orders on CPython 3.15. Check every timed request. Select the lowest sum of 72 per-application medians in the first group in pass one, breaking ties in published order.
4. Require a ratio of at least 1.10× against the original reader across the second group in both passes to consider a shortcut over the reference. Also check the selected reader with new examples before using it in an interface. If the selection fails a later check, keep the original reader.
5. Measure the total time to answer separately. A reading improvement does not imply a faster program. The application loop and the method that already has coefficients answer different questions. Include both controls and report small-input losses. Test fresh launches before recommending a command.
