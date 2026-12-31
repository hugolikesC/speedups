# Ink volume from four binomial weights

Let the three adjustment counts describe width, height and film thickness. They are nonnegative and sum to less than n. Expanding the volume gives products of k distinct counts. Marking one step in each selected count consumes k steps and splits those counts into two parts each. Including unused allowance leaves 4+k parts sharing n−1−k steps. Stars and bars gives C(n+2,3+k) choices, including zero when n is too small.

The solver groups coefficients by k and factors out n(n+1)(n+2)/720. The generator bounds the four coefficients by 1500000, 987500, 200000 and 12500. Through n=512 both cubic factors contain a multiple of six from three consecutive integers. Cancelling both sixes keeps the remaining product below 7.6 × 10¹⁸. Larger budgets use big integers before multiplication can overflow.

The operation count is constant. Other dimensions or increments require new bounds.
