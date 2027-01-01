# When two repeating schedules show the same number

One display advances every $a$ seconds and the other every $b$ seconds. They use the same $m$ labels and repeat from zero. They may have started at different times. Given two signed offsets $u,v$, count seconds $0 \le i < n$ when

$$
\lfloor(i+u)/a\rfloor \bmod m
=
\lfloor(i+v)/b\rfloor \bmod m.
$$

This is the question behind [two display boards](../fresh/V/workload.py). The direct program can express it in one line. A practical difficulty is that the common cycle can be longer than the observation. Even visiting only the instants when a display changes can be expensive.

## One interval

Hold the first display on its unwrapped tick number $j$. The second matches exactly when $(i+v-jb)\bmod P < b$, where $P=mb$. For any signed integer $t$, use the quotient and nonnegative remainder $q,r$ in $t=qP+r$ and define

$$
G(t)=qb+\min(r,b).
$$

Then $G(t+1)-G(t)$ equals one on the first $b$ positions of a period and zero elsewhere. Over $[L,R)$ with the first display fixed, the answer is $G(R+v-jb)-G(L+v-jb)$. This handles a partial tick at either end, including a window entirely inside one tick. Floor division is essential for negative offsets.

## Many intervals at once

After those two ends have been handled, let the first complete tick begin at $L$ with unwrapped label $j$. Put $c=L+v-jb$ and $s=a-b$. On the next complete tick $L$ increases by $a$ and $j$ increases by one. So the starting argument of $G$ increases by $s$. For $k$ complete ticks, the desired sum is

$$
\sum_{x=0}^{k-1}\big[G(sx+c+a)-G(sx+c)\big].
$$

With $q=\lfloor t/P\rfloor$, let

$$
H(t)=(q+1)t-Pq(q+1)/2.
$$

The identity $G(t)=H(t)-H(t-b)$ holds for all signed integers. If $r\ge b$ both terms have quotient $q$ and their difference is $(q+1)b$. If $r<b$ the second quotient is $q-1$ and the difference is $qb+r$. These two cases are exactly the definition of $G$.

Expanding the difference of the two $G$ terms gives four sums of $H$. The plain linear terms cancel. For each offset $d$ in $c+a,c+a-b,c,c-b$ and $y=\lfloor(sx+d)/P\rfloor$, the remaining doubled term is

$$
2[H(sx+d)-(sx+d)]=(2d-P)y+2sxy-Py^2.
$$

The project already sums $y$, $xy$ and $y^2$ by reducing the divisor of an integer line. Use the four sign choices $+,-,-,+$, then halve the total exactly. The work in these four reductions grows logarithmically with the divisor under unit-cost integer arithmetic. The bit cost of large integers still matters. No loop over the joint period or the number of seconds is needed. Equal tick lengths leave a constant relative displacement, and a single label always matches.

## A small check

With $a=3,b=5,m=100,u=v=0$, the matching positions below ten are 0, 1, 2 and 5. Advancing both starting offsets by three and observing seven seconds leaves just one match. [The frame example](examples/BH/examples.py) computes the same result by intersecting the two intervals for each possible frame.

## What was checked

The [24 example files](examples) give **370 distinct input tuples** with a derivation or independent description of the expected count. Of these, 188 allow direct enumeration with at most 2,000 positions, and 182 have more than 100 billion positions. The shifted seven-second example above was in a contributor’s description and was also added to that file’s executable list. The [test driver](check_clocks.py) checks both equality and inequality, including subtraction of an offset. It asks which calculation will run before attempting a huge call.

The driver also compares 24,000 small random cases with literal iteration, including negative offsets. For 400 further large cases it swaps which display defines the intervals and checks a different polynomial with a separate floor-sum implementation. The two approaches still share mathematical ideas. The independently constructed examples help cover mistakes common to both.

## Measuring the difference

Keep the [earlier prototype](prototype.py) as a control. It visits one interval of the slower display at a time within a single joint cycle, then multiplies complete cycles. Its original limit was 200,000 tick changes per cycle and it only covered unshifted inputs. Compare both arithmetic paths on unshifted inputs inside that limit, separately for short cycles and cycles near the limit. Also time fresh analysis and a call on a large example from each file. A huge request with no feasible plain measurement has an elapsed time only. Never infer a ratio by extrapolating from a shorter loop.
