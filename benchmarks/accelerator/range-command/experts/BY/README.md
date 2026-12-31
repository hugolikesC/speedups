# Exact metronome time for progressive warmups

At level j, pairing the first and last settings gives the same mean period as pairing the second and penultimate settings. The mean is the target plus j increments. Each setting has the count-in and j+1 bars. Level j occurs in n−j sessions, with 2j+1 settings each time.

Summing this weighted quadratic gives the factored polynomial in the solver. Its second central difference at n is the duration of level n alone, and the first two totals are zero and one count-in plus one bar at target speed. These identities determine every total.

Both timing parameters are multiples of five milliseconds, reducing the denominator to twelve. The numerator fits signed 64 bits through 2048 sessions and four 64-bit limbs through 10¹². These bounds rely on the specified meters and periods. Independent checks interpolate the degree-five total from six short plans.
