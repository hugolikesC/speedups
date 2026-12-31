# Two cutoff days for warehouse overtime

The forecast on day x is g x(x+1) + b, with positive growth g and negative initial gap b. It increases strictly. Since (2x+1)² equals 4x(x+1)+1, the first day with g x(x+1) above u is (isqrt(4 floor(u/g)+1)+1) divided by two, rounded down. Use u = −b to exclude zero overflow and u = limit−1−b to include equality at the booking cap. Both cutoffs can fall on the same day.

The difference between successive values of (x³−x)/3 is x(x+1). For rising bookings, multiply the endpoint difference by g and add b per day. Fully booked days contribute the cap. Each overflow day incurs one callout. The new rate applies from the change day onward.

The solver uses constant arithmetic work and storage for this schema. Checks compare small campaigns with the daily loop and literal expression. Large checks recursively split days until equal endpoint costs certify constant pay by monotonicity.
