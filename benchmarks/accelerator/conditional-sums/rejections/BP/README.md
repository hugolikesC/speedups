# Checking coefficient types before computing prices

Each case changes one coefficient in an eight-slot price schedule. All three coefficients of every condition must be plain integers, including those in a nested alternative.

In the discount schedule, `boollead` supplies True for the leading coefficient. `floatlinear` supplies the float −7.0 for the linear coefficient. `digittext` and `listconstant` replace the constant 10 with a string and a single-item list. Correcting these values discounts slots 2 through 5 inclusive, giving 154 in total.

The loading schedule adds rush fees at slots 3 through 5 and gate fees at 0 and 7. In the gate condition, `fractionlead` supplies −1.5, `tuplelinear` wraps 7 in a tuple, and `nullconstant` and `boolzero` replace zero with None and False respectively. The corrected total is 56.
