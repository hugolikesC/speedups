# Pool admission renewals with a late fee per family

A pool models one family renewing a fixed number of admission passes
each day. Day zero opens the renewal period. The early price applies
per pass, then the regular price holds through the deadline. A family
renewing on the deadline owes no late fee.

The next day adds one fee increment to the invoice. The second late
day adds two more increments. After d late days the fee is the increment
times d(d+1)/2, subject to a cap. The increment is even in cents, so
the calculation uses whole cents throughout. A quadratic comparison
selects the cap starting at the first equal or higher amount.

The direct loop locates that switch once using an integer square root.
The checks independently accumulate daily increments. The model assumes
equal family sizes and a fixed price schedule. Large horizons test
integer arithmetic beyond realistic renewal periods.
