# Totalling tapered sail cuts by finite differences

The result is the area in square millimetres of one sample of every offered sail. Divide out the common panel pitch. Each panel contributes a width affine in grade and panel index. Summing over panels with an affine upper bound raises the total degree to at most two. Summing again over the extra heights leaves a cubic in grade.

For the trimmed head width, grade increment and flare, the first four grades have coefficient triples (1,0,1), (5,5,13), (12,24,50) and (22,66,126). Their successive differences give the Newton coefficients. Summing each binomial basis term of order k over n grades gives the binomial coefficient choosing k+1 from n. Factoring the resulting polynomial leaves one exact division by 24.

The calculation uses a fixed number of integer operations. Larger totals require wider integers. Changing the panel bounds or taper would require deriving new coefficients.
