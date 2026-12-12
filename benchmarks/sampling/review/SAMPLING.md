# Why vanishing relative regret needs more than n / log n reads

Fix $0<h<1$. A batch has $n$ positions and $k$ distinct keys. The direct route costs $n$ and grouping costs $k+hn$. A policy reads keys at up to $q$ chosen positions, possibly adaptively, then commits to one route. Keys come from an unrestricted alphabet and can have arbitrary multiplicity. There is no side information. Regret is excess work over the cheaper route on that batch.

Let $R$ be the infimum over policies of the supremum over fixed batches of expected regret. Expectations average the policy's independent randomness. With free reads and $q=o(n)$,

$$
R/n=\exp(-\Theta_h(A)),\qquad A=\max(1,q\log n/n).
$$

These notes give a coefficient proof of the upper bound and a change-of-measure proof of the separation in the lower bound. Logs are natural. The rates concern modeled work.

## Upper bound

For $0<q<n$, include each position with probability $p=q/(2n)$ independently. If the selected count exceeds $q$, go direct without reading. For the analysis keep the hypothetical full sample. Write $u=1-p$, $d=\lfloor\log n/\log 9\rfloor$ and let $J$ have distribution $\mathrm{Bin}(d,1-u^2)$. Estimate $k$ by adding

$$
g(x)=1-(-u/p)^x\,\Pr(J\ge x)
$$

for each key with sampled frequency $x$. This uses only the distribution of $J$. Unseen keys have $g(0)=0$. Group if the estimate is at most $(1-h)n$.

For a class of size $s$, the sample count $X$ is binomial. Interchanging the sum over $X$ and the tail of $J$ gives the deficit $b_s=1-Eg(X)=u^s E[(-1)^J\binom{s-1}{J}]$. The binomial series then gives

$$
\sum_{s\ge1}b_s z^{s-1}
=\frac{u}{1-uz} E\left[\left(\frac{-uz}{1-uz}\right)^J\right]
=\frac{u^{d+1}}{1-uz}\left(\frac{u-z}{1-uz}\right)^d.
$$

To extract coefficient $s-1$, truncate the geometric series to $s$ terms. The final factor has modulus one on the unit circle and no poles on the closed disk. Parseval's identity bounds this coefficient by $u^{d+1}\sqrt{\sum_{j=0}^{s-1}u^{2j}}$. Since $\sqrt{s}\le s$, the total absolute bias is at most $B=nu^{d+1}$.

Because $u/p\ge1$, each contribution has magnitude at most $1+E[(u/p)^J]=1+[u(1+2u)]^d$. Counts of different keys are independent before imposing the cap. At most $np$ classes are observed in expectation. Thus the variance is at most $V=np(1+[u(1+2u)]^d)^2$. The probability of overflow is at most $2u/q$ by Chebyshev.

A wrong route costs at most the absolute estimation error except on overflow. Therefore $R\le B+\sqrt V+2nu/q$. Using $3^d\le\sqrt n$ and $\sqrt p/u\le\sqrt2$ gives

$$
\frac{B+\sqrt V}{n}\le(1+\sqrt2)\exp[-q\log n/(2n\log9)]+\sqrt{p/n}.
$$

For $q\ge n/\log n$ the overflow fraction is $O(\log n/n)$. For bounded $A$ one may also group with probability $1-h$ without sampling, guaranteeing $R/n\le h(1-h)$. Together these give the upper rate.

## Two weight laws

Set $L=\lceil\log n\rceil$, $M=16L^2$. Take positive nodes $1,2,16j^2$ for $1\le j\le L$. Include zero with weight one and give each positive node weight

$$
w_x=-\prod_{y>0,\ y\ne x}\frac{y}{y-x}.
$$

Interpolation at zero cancels all moments through degree $L+1$, including mass. Normalize the positive and negative parts by their common mass $T$ to get two laws for $X$, of common mean $\mu$.

Both $1\le T\le3$ and $1\le\mu\le4$. The weight at 1 is negative. The positive weight at 2 is at most $4/3$ since $\prod_j(1-1/(8j^2))\ge1-\sum_j1/(8j^2)\ge3/4$. For a square node the other squares contribute an absolute product $2(L!)^2/((L-j)!(L+j)!)\le2$. Hence $|w_{16j^2}|\le 4/(210j^4)$. Sum these bounds using $\sum j^{-2}\le2$. The negative part has no atom at zero, so its normalized mean is at least one.

## A uniform bound for the hidden gap

Let $W$ sum independent exponential waits with one rate per positive node. The distribution function $F(t)$ equals $\sum_x w_x e^{-tx}$. Indeed its Laplace transform is $z^{-1}\prod_{x>0}x/(z+x)$, with partial fraction coefficients $1$ at zero and $w_x$ at $-x$.

For $0<t\le1/2$, increase every rate by $s=4/t^2$. Under these tilted laws,

$$
E_s W\le 2/s+\int_0^\infty\frac{dx}{s+16x^2}
=2/s+\pi/(8\sqrt s)<t/2.
$$

The event $W\le t$ now has probability at least $1/2$. The original density divided by the tilted density is $e^{sW}\prod_{x>0}x/(x+s)$. Integrating a decreasing function and then integrating by parts gives

$$
\sum_{x>0}\log(1+s/x)
\le 2\log(1+s)+\int_0^\infty\log(1+s/(16y^2))\,dy
=2\log(1+s)+\pi\sqrt s/4.
$$

Thus, uniformly in $L$,

$$
F(t)\ge \frac{e^{-\pi/(2t)}}{2(1+4/t^2)^2}\ge e^{-5/t}.
$$

For the last step $t\log(1+4/t^2)$ increases on this interval since its derivative is at least $\log 17-2>0$. At $t=1/2$, $\pi/2+(\log2)/2+\log17<5$.

## Indistinguishable reads

Choose $N=\lceil8192An\rceil$ independent label weights from one law, with sum $S$. Fill $m=\lfloor n\min(h,1-h)/2\rfloor$ slots independently with probabilities $X_i/S$, using any fallback if $S=0$. Other slots will be identical in both worlds. Given the weights, fresh random-slot reads have this same independent law, even adaptively. Repeated positions can be remembered.

Set $Q=\lceil An/\log n\rceil\ge q$. Propose $8MQ$ independent uniform labels and accept each occurrence of label $i$ independently given the weights with probability $X_i/M$. For every fixed weight vector with $S>0$, the unlimited stream of accepted labels consists of independent draws with probabilities $X_i/S$.

Condition only on the proposed labels. At a label with $r$ proposals, any specified acceptance pattern with $a$ successes has probability $E[(X/M)^a(1-X/M)^{r-a}]$. For $r\le L$ these agree exactly between worlds. Their product over labels also agrees. The mean visits per label are at most $L/32$ eventually, so the probability any label exceeds $L$ visits is at most $N(e/32)^L=o(1)$ by a binomial tail bound.

Separately, $\Pr(S<N/2)\le 4M/N$ by $\operatorname{Var} S\le NM\mu$ and $\mu\ge1$. For each fixed weight vector with $S\ge N/2$ the acceptance count is binomial with mean at least $4Q$. Chebyshev bounds the probability of fewer than $Q$ acceptances by $4/(9Q)$. Fill shortages by a common rule. Comparing each truncated experiment to its unlimited counterpart bounds the total variation distance between the two adaptive transcript laws by

$$
N(e/32)^L+2\left(4M/N+4/(9Q)\right)=o(1).
$$

The moment comparison never conditions on the total weight or on enough acceptances.

## Distinct counts and the two decisions

Set $t=m/(N\mu)=\Theta_h(1/A)$. In each world the random slots have a distinct count centered near $K=N E[1-e^{-tX}]$. The centers differ by

$$
\Delta=NF(t)/T\ge n\exp[-O_h(A)]=n^{1-o(1)}.
$$

Here $A=o(\log n)$ and $t\le1/2$ for large $n$. When $S>0$ the count's conditional variance is at most $m$ by nonpositive covariance of occupancy indicators. Its conditional mean differs from $\sum_i(1-e^{-tX_i})$ by at most

$$
m\sum_i X_i^2/(2S^2)+|m-tS|.
$$

Indeed $e^{-a}-(1-a)\in[0,a^2/2]$ for probabilities $a$, and taking the $m$th power amplifies differences by at most $m$. Changing the exponent uses the unit Lipschitz bound on $e^{-x}$ for $x\ge0$. The first error is at most $mM/N$ when $S\ge N/2$. The variance of $tS$ is at most $t^2 NM\mu$, and that of the exponential sum is at most $K\le m$. All errors together are $O_p(\sqrt n\log n+\log^2 n)=o_p(\Delta)$.

Choose the number of distinct filler labels nearest $(1-h)n$ minus the midpoint of the two centers. Both centers lie in $[0,m]$, and $m\le n\min(h,1-h)/2$, so this is between one and $n-m$ eventually. Use disjoint names from the random slots. With probability tending to one the two worlds prefer opposite routes and a wrong answer costs at least $\Delta/3$. Under equal priors the decision error is at least $1/2-o(1)$ by the transcript bound. This gives worst fixed-batch regret at least $(1-o(1))\Delta/6$.

## Budget variants

For arbitrary budgets the vanishing condition is $q\log n/n\to\infty$. One can cap larger budgets at $\lfloor n/\sqrt{\log n}\rfloor$ and still meet this condition. Conversely, any subsequence with bounded $q\log n/n$ falls under the lower bound.

The same rate for $q=o(n)$ holds if only the expected read count on every fixed batch is bounded by $q$. Build the lower-bound worlds for a cap of $\max(1,\lceil4q\rceil)$. This only multiplies $A$ by a bounded factor. A truncated decision still has error at least $1/2-o(1)$ under the equal prior. Markov bounds the probability of truncation by $1/4$, leaving at least $1/4-o(1)$ error for the original policy. The hard-cap upper policy already meets the expectation constraint.

## Positive read fees

For any fixed price $c>0$, a budget of $\lceil6n\log\log n/\log n\rceil$ suffices for expected excess $O_c(n\log\log n/\log n)$ including fees, since $6/(2\log9)>1$.

For a lower bound take $q=\lfloor\epsilon n\log\log n/\log n\rfloor$ for sufficiently small fixed $\epsilon>0$ so $\Delta\ge n/\sqrt{\log n}$ eventually. Let $E$ mean stopping with direct execution by read $q$. This event is measurable from the truncated transcript, even without a cap. In the grouping world $E$ incurs the gap on typical batches. In the direct world $E^c$ costs at least the smaller of $cq$ and the gap. The two event probabilities sum to at least $1-o(1)$. Thus expected excess under the equal prior is at least $(1-o(1))\min(cq,\Delta/3)/2$, giving the matching order.
