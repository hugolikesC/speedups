# Sixteen phases and an unfinished period

Every schedule starts at phase zero. Let P be 10¹⁵ divided by 16 and q be P minus one. The controls use these exact results.

* **initial** swaps two counters with opposite corrections and adds their old difference to a third. The first two states are (−3, 9, 16) and (10, −4, 4). The third is (−2, 8, 18).
* **seam** shifts in the numbers 1 through 16 and starts again at 1. Keeping the last four entries after 17 ticks gives (14, 15, 16, 1).
* **ceiling** averages 16,384 per tick. The final 15 increments fall 15 short of that average times 15. Starting at 16,398 gives 2⁶³−1, with the previous balance 16,397 lower.
* **floor** subtracts counters 3 through N−1 for N equal to 2³². Eight extra deductions per period and seven in the final prefix give N/2−1 extra deductions. Starting at −4 yields (N, −N²/2).
* **ledgers** adds one, then posts the running count and its cumulative sum at phases 5 and 14. Fourteen extra ticks advance only the first two postings. The result is (q+1, choose(q+2, 2), choose(q+2, 3), 136q+105).
* **differences** uses a shift S with S¹⁶ equal to zero. Each period applies I+S twice, fourteen more times and once in reverse. One extra phase gives exponent 15q+2. The last unit vector therefore yields binomial coefficients of orders 15 down to zero.
* **exchange** maps (x, y) to (y−136, x+136) each period. After odd q, nine phases transfer 45 back, giving (−132, 214).
* **rollover** clears the pending counter and posts 136 per period plus the opening adjustment once. The final tuple is (0, 136P−329, 136).

The checker independently powers homogeneous matrices, bounds absolute dot products and compares all prefixes across three short periods with literal updates.
