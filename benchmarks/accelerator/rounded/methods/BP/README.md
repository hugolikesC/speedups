The solver totals cubic charges in x and y, where y is the floor of
`(a*x+b)/d`. Divide both coefficients by d, keeping nonnegative remainders.
Replace the remaining staircase by its maximum height. For each level below
that height, subtract the missing increments before its first crossing.
The crossing index is another floor with a smaller denominator. Taking
differences lowers binomial order by one, while summing a prefix raises
it by one. Six local coefficients therefore suffice after removing pure x
terms. Euclidean reduction takes O(1+log d) steps with constant integer
storage. Large integers still require extra memory and arithmetic work.
