# Hourly charges and iterator binding

Each case changes one part of a valid hourly bill. In `renamed`, the loop
and formula consistently use `j`, but the interface requires `x`. In
`slope`, the linear term multiplies `b` by the base price instead of the
hour. In `nested`, an extra iterator repeats each charge ten times.
The filter in `guard` drops hour zero. The corrected peak bill charges
12 for each of ten hours and adds the hour number from 2 through 7,
giving 147.

In `shifted`, the stop adds an extra hour. In `missing`, the reserve
price is absent. In `unused`, the shift parameter has no reference.
In `boolean`, the rate is a Boolean. The corrected standby bill charges
17 and 16 at hours 3 and 4 and 9 for each remaining hour, totaling 87.
