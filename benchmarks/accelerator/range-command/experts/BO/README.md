# Adding punch-card discounts without listing the cards

For s specialty drinks, pastry counts range from zero through 2s and average s. Specialty and pastry punches therefore have equal totals. With d drinks, summing over s gives d(d+1)(2d+1)/6 regular punches and d(d+1)(4d+5)/6 punches of each other kind.

Summing those cubics for d below n gives n(n−1)(n+1) times a weight, divided by twelve. The weight is n times the regular reward plus 2(n+1) times the combined specialty and pastry rewards.

One consecutive factor supplies three. For odd n both neighbors are even. For even n the weight is also even. Cancelling these factors before multiplication preserves exact cents.

The generated prices bound the weight by 48n + 38. The solver uses signed products only within proven limits, switching to big integers for larger products. It takes a fixed number of arithmetic operations for thresholds through 10¹².
