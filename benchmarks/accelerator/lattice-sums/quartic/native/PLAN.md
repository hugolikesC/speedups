# A native fourth-degree sum for the first answer

The [Python calculation](../RESULTS.md) can handle the tallies required by [two schedules](../../RESULTS.md) and [grids with shared limits](../../../grid-totals/RESULTS.md). This experiment asks whether the same reduction works in a standalone program. The immediate comparison measures only arithmetic. A command must also read the input and pay for startup.

Evaluate a polynomial at all integer positions x from zero through n−1 and y = floor((a·x+b)/d). The coefficients multiply the fifteen terms in increasing total degree and within each degree by increasing power of y. Inputs have 0 ≤ n ≤ 10¹⁵, |a| ≤ 10¹⁵ and 1 ≤ d ≤ 10¹⁵. The signed intercept can reach 10³² in magnitude, and signed coefficients 10⁶⁰. This leaves room for translating the origin when a boundary is active on only part of the grid.

## Selection rules before timing

1. Compare 24 independently written Go routines with no third-party libraries. Use one process and one Go scheduler thread. Give each routine typed integers and no previous answers or saved plan. All inputs must remain unchanged. Check all fifteen individual terms, random signed cases, huge periods with known totals, and large finite differences against independent Python arithmetic.
2. Exclude a routine on an incorrect result, exception, input mutation or a result changed by a later call. Check each recorded timing against the expected integer as well.
3. Build 96 initial and 96 additional jobs. Each group crosses six shapes and four sizes. Include small divisors, dense polynomials, a single fourth-degree term, long Euclidean chains, nearly flat lines and discrete primitives. Use the same number of jobs for each shape and size. Vary the offset and coefficient magnitude, including values well beyond fixed-width integers.
4. Run seven shuffled blocks per input. Reverse method and job order on pass two. Choose by the smallest sum of first-pass per-input medians on the initial 96 cases, then report both passes on the other 96. Use the listed order to break a tie. Report per-shape losses and the strongest alternative. Distinguish this comparison among arithmetic routines from a launch result.
5. Require a second check through the actual grid or schedule interface before including a method in a released command. No worker code runs outside its own explicit calculation.
