# Counting rounded units

`solve(n,a,b,d,c)` sums `(1,x,y,x²,xy,y²,x³,x²y,xy²,y³)` weighted by c for `0≤x<n`, with `y=(a*x+b)//d` and positive d.

For fixed unit prices, count rounded units directly. Floor division removes whole slopes and offsets, including negative ones. For the remaining line, write `a*n+b = h*d+r`. Counting horizontal strips backwards gives another floor sum with arguments `(h,d,r,a)`. Each swap reduces the denominator.

Mixed and cubic costs use binomial coefficients. Summing `C(x,i)` over a prefix of length L gives `C(L,i+1)`. Subtracting missing prefixes from a rectangle preserves total degree while exchanging axes.

Both methods take logarithmically many reductions. Large integer products still cost time.
