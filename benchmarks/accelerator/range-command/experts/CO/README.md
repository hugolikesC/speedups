# Exact wood volume for a divider catalogue

Every layout appears at all n heights. Their mean is integral because every rise is even. Let c be cell width and t be panel thickness. For divider counts a and b, removing the slots leaves effective length `(2c+t)ab+c(a+b)`.

Both terms are symmetric. Adding the diagonal to the full square and halving counts each layout once. The resulting sums of `ab` and `a+b` are `n(n+1)(3n+1)(n+2)/24` and `n(n+1)²/2`. Total length times thickness and summed height gives cubic millimetres.

Through 10,000 sizes the length numerator fits in 64 bits. Above that, cancelling three leaves two factors below 2¹²⁸. Their arbitrary-precision product divides exactly by eight. These bounds assume the supplied dimensions and n up to 10¹². Tests independently extrapolate from seven literal catalogues using finite differences.
