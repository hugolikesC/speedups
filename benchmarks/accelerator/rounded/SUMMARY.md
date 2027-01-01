# How to price a staircase in one calculation

A shipment needs one more box every time its size crosses a multiple of five. Suppose five orders contain 9 through 13 items and their per-box prices are 10, 12, 14, 16 and 18. The box counts are 2, 2, 3, 3 and 3. The total is 188. A loop is fine here. Now consider a long production schedule in which the price also depends on the order number, the square of the box count or the interaction between the two.

The method covers a precise family of problems. At position x the rounded value y is the floor of (a·x + b) / d. The charge may be any polynomial in x and y of total degree up to three within the input bounds. Every calculation returns one exact integer. Negative values round down, so an adjustment of minus one fifth becomes minus one. Replacing floor division with truncation would change some bills.

## Turn the calculation sideways

Remove the whole part of the slope and the intercept. The remainder describes a rising staircase starting at zero. Take its final height and imagine every step reached it from the beginning. The resulting charge is a polynomial in the position alone. Its sum follows from the ordinary formulas for powers of consecutive integers.

This overcharges the early positions when rates are positive. To correct the sum, look across the staircase one level at a time. For each level, find the first position that reached it. Subtract the cost of that extra level from all earlier positions. A difference in the level lowers the degree of the charge. Summing that difference up to the crossing restores at most one degree.

The crossing itself is another rounded line, this time in the level number. That makes the whole correction another problem of the original form with a smaller denominator. For higher powers we can reflect a steep remainder to keep at most half the denominator at the next step. When there are no more changes, a polynomial sum finishes the job. Even a long staircase needs only a short sequence of reductions.

## Find out where it pays

We checked 24 general methods against independent calculations on 4,224 problems each. Then we ranked the methods on 24 applications at three lengths. The first two finished close together. We kept the first winner for two passes over a different collection of applications. The selection rule and code were public before recording times. Every timed call returned the exact expected integer.

At 200,000 positions the ordinary loops in the second collection averaged 25.93 and 25.63 milliseconds. The selected method took 6.14 and 6.32 microseconds. Dividing the sums of job medians gives 4,220× and 4,055×. All 24 applications improved in both passes. This comparison starts with the numbers in memory and Python already running. It includes a complete calculation without previous answers. It excludes reading a formula, validating public inputs and starting Python.

At eight positions, the same method won only 15 and 13 of the 24 comparisons. A simple loop can finish before the reduction has paid for itself. Even at 200,000 positions, code written for just one application often did better. The tailored solvers averaged 4.91 and 5.00 microseconds there and beat the general method on 17 and 18 applications.

We also tested lengths of 10¹⁵ on the same Apple Silicon Mac. The selected method averaged 7.62 and 8.74 microseconds across the transfer applications. We checked the answers by a second calculation based on binomial coefficients. No ordinary loop at that length was timed, so the experiment gives no measured loop speedup here.

The practical question is whether a program needs all the positions or just their total. When it needs the entries themselves, this method cannot eliminate the work of producing them. When a single rounded line describes the changes and only the total matters, the shortcut can work on the first calculation.

[All timings](RESULTS.md) · [Derivation and example](README.md) · [Decision rule](PLAN.md)
