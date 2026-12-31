# Packing payroll from two shift intervals

Both quotas are attainable at peak production. The regular quota rounds down below the positive peak. The stretch quota rounds up to at most the peak and always exceeds the regular quota. Counting every regular award once therefore covers stretch shifts too.

For trend t and margin c, completing the square gives the stretch test
`(2*x - t)**2 <= t*t + 4*c`. The strict regular test subtracts one from the right side. Both bounds are nonnegative. With integer square root r, the last qualifying index is `(t+r)//2`. Subtracting this index from t gives the first by symmetry. Clip both endpoints to the run.

Crew size increases by one each shift, so endpoint averages give total worker shifts for base and extra pay. This uses at most two integer roots and assumes the supplied payroll structure. Checks compare direct totals, including equality at both quotas, and independently subdivide each production slope for runs of up to `10**15` shifts.
