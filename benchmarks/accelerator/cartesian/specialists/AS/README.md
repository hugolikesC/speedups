# Summing postcard paper mass in three scans

`solve` assumes the fixed postcard formula and does not inspect `expr`. The tables come in this order. A job `(l,s,f,b)` gives ordered lots, spare lots, front plates and back plates. A layout `(w,h,p,c)` gives width, height, sheets per lot and fixed setup sheets. A stock `(a,k,t,d)` gives paper weight, coating weight, trim per edge and test sheets per plate.

One combination consumes `((l+s)*p + c + (f+b)*d)*(w+2*t)*(h+2*t)*(a+k)` micrograms. For N jobs, let L sum `l+s` and P sum `f+b`. Sheet demand becomes `A + P*d` where `A = L*p + N*c`.

Expanding the area gives sheet mass as the dot product of layout vector `V = (w*h, w+h, 1)` and stock vector `U = (a+k)*(1, 2*t, 4*t*t)`. Distributing demand gives the total

    dot(sum(A*V), sum(U)) + P*dot(sum(V), sum(d*U))

Multiplying within each row before summing preserves correlations. Each table needs one pass and a fixed number of integer accumulators. A lone layout or stock permits direct substitution. Repeated rows count separately and any empty table gives zero.
