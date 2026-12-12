# How much can a sample tell a reuse policy?

[Read the eight-job example](SUMMARY.md) or run `python3 -B check.py` with Python 3.10+ and its standard library. All results concern callback units. Measure wall times separately.

## Scope

A fixed batch of $n\ge1$ positions has $k$ distinct keys from an unrestricted alphabet. Equal keys give interchangeable results. Each callback costs one. Direct execution costs $n$, while full grouping costs $k+H$ where $H=hn$ for a known fixed $0<h<1$. A policy sees only the keys at up to $q$ positions of its choice, then commits to one route. Its private randomness is independent of the batch. Regret is the excess over $\min(n,k+hn)$. The worst case takes the supremum over fixed batches **after** averaging over the policy's coins.

With free probes, the smallest worst expected regret divided by $n$ is

$$
\exp[-\Theta_h(\max(1,q\log n/n))]\qquad(q=o(n)).
$$

The wasted fraction can vanish exactly when $q\log n/n$ tends to infinity. Larger budgets may leave probes unused. With a fixed positive extra charge per probe and no budget cap, the optimal total worst expected regret is of order $n\log\log n/\log n$. All logs are natural unless a base is shown.

Adaptive probes and arbitrary multiplicities are allowed. The model excludes variable callback costs, side information, partial caching and changes of route during execution.

## A layout that hides repeats

In the map-limits example, 64 different keys come first. Each of eight blocks contains 448 copies of the first key followed by 64 fresh keys. Inspecting the last 64 of each block misses every repeat. Instead, after the prefix take three uniform tail positions without replacement and group on a match anywhere in those 67 keys.

The miss probability is $\binom{512}3/\binom{4096}3<1/512$. This gives fewer than 583 expected callbacks, compared with 4,160 direct and 576 grouped. Table and probe costs are excluded here. Change the tail to 513 positions with just one duplicate pair and no prefix matches. Now three probes miss with probability $43775/43776$. Even 512 probes miss with probability $2/513$.

## What do the observations certify?

If $q$ different positions reveal $s$ distinct keys, copies and new keys can complete even an adaptive transcript to any $k$ from $\max(1,s)$ to $s+n-q$. The sharp direct and grouping regret caps are

$$
D=\max(0,n-H-\max(1,s)),\qquad G=\max(0,H+s-q).
$$

`after_reads(n, q, s, H)` returns both caps and the grouping probability $D/(D+G)$ that balances the extremes. Take $0/0$ as zero. A zero cap certifies an optimal route.

Under deterministic sampling the sharp worst regret is the maximum of $\min(D,G)$ over feasible $s$. Allowing a final coin gives the maximum of $DG/(D+G)$. Any $s$ and either extreme can be forced. Extra free reads can always be ignored. On eight jobs with $H=2$ and $q=3$ these guarantees are $2$ and $6/5$. Randomizing positions as well gives $8/11$.

<details>
<summary>Proof for the eight-job game</summary>

With $n=8$, $hn=2$, a deterministic selector can receive three different keys. The remaining five can be fresh or repeat the first. Direct risks 3 and grouping risks 2. Always grouping attains 2. Without probes, grouping with probability $5/7$ equalizes the two extreme losses $2p$ and $5(1-p)$ at $10/7$.

For randomized probes compare eight unique keys against four pairs. Shuffle positions and assign class labels uniformly without replacement from eight names. Even adaptive probes of fresh positions expose the multiset in random order. Answer repeated reads from memory and pad a shorter transcript to three fresh probes. Four pairs give three different labels with probability $\binom{4}{3} 2^3/\binom{8}{3}=4/7$. On that event the transcript and private coins have the all-unique law. Grouping with probability $p$ on that law risks at least $\max(2p,8(1-p)/7)$. Some fixed input is at least as bad as the larger of these two averages. The minimum is $8/11$.

`choose_eight` groups on a match and otherwise with probability $4/11$. The checker verifies the upper bound on all 4,140 equality patterns and all 56 triples. Each pattern numbers keys in first-occurrence order. Tossing the coin before reading any keys costs $3(1-4/11)=21/11$ expected reads. This particular rule ties the no-probe coin at a fee of $(10/7-8/11)/(21/11)=18/49$ per read.

</details>

## Selectors for arbitrary batch sizes

`pair_plan(n, H, fee=0)` returns probabilities for immediate grouping and a uniform pair test, plus a regret bound including fees. The test groups exactly on a match at two distinct positions. Any remaining probability goes to direct execution. With a million jobs, free probes and $H=500{,}000$ the bound is 249,647.5 versus 249,999.75 rounded for the best no-probe coin. For $n\ge2$ this plan is defined even if the best route is already known. The saving grows as $\sqrt n$ for fixed $h$ and fee.

`choose_group` returns a route and the number of keys read. Supply a budget, total overhead, stable hashable key reader and independent uniform integer draws. Zero budget goes direct. Full budget takes a census.

~~~python
from random import Random
from check import after_reads, choose_eight, choose_group, pair_plan

direct_cap, group_cap, p = after_reads(8, 3, 3, 2)
immediate, inspect, bound = pair_plan(10**6, 500000)
rng = Random(42)
keys = [3, 1, 4, 1, 5, 9, 2, 6]
group = choose_eight(keys.__getitem__, rng.sample(range(8), 3), rng.randrange(11))
decision, reads = choose_group(8, 3, 2, keys.__getitem__, rng.randrange)
~~~

The examples use positional arguments. Only `choose_eight` targets the exact eight-job game. `choose_group` uses up to one draw per position. Use integers or `Fraction` for exact fees. Floats keep their binary value.

The checker also verifies 37 completion intervals, 11,160 pair risks and 198 no-match counts. It enumerates 704 frequency-estimator distributions, 512 inclusion masks for the executable selector and 164 probability identities for the lower bound. Proofs follow.

<details>
<summary>Exactly when is a probe fee too high?</summary>

Let $0<H<n-1$ and let each probe cost an extra $c\ge0$. Put $p=(n-1-H)/(n-1)$ and $v=pH$. Choosing grouping with probability $p$ and direct otherwise has worst regret $v$ at $k=1,n$. With a cap of at least two, some policy strictly improves on this if and only if $2c<v$.

Give all-distinct inputs probability $p$ and all-equal ones probability $1-p$, with random labels as above. Either immediate decision costs $v$ on average. A first key reveals nothing, so stopping before probe two still incurs average route regret $v$. Continuing costs at least $2c$. This proves necessity and optimality of the blind coin without observations.

Conversely, use the blind coin except with probability $\alpha$. In that branch take two distinct positions and group exactly on a match. Both extreme inputs now cost $(1-\alpha)v+2c\alpha$. Every interior class count had slack of at least $d=\min(p,1-p)$ under the blind coin. The new branch incurs route regret at most $n-1$, so $\alpha=d/(d+n-1)$ keeps every interior cost at or below the new extreme costs.

**A price of 1/2 on eight jobs.** The threshold is $5/7$. At $c=1/2$ split 63 equally likely tickets into 40 for grouping, 16 for direct and 7 for the uniform pair test above. The checker verifies worst regret $29/21$ on all 22 multiplicity profiles. For a lower bound shuffle and relabel eight singles, one class or two equal classes with prior weights $29,6,7$ out of 42. Either immediate decision costs $58/42$. A first key leaves this prior unchanged, so stopping there only adds a fee. After two fresh probes, a match certifies grouping under this prior and a mismatch leaves weights $29,0,4$. Going direct then costs $16/33$ in expectation, less than even a perfect third probe. Probing therefore costs at least $1+(33/42)(16/33)=29/21$.

</details>

<details>
<summary>How much can just two probes save?</summary>

For a hard cap of two, let $a=n-H$ and $\lambda_*=\min(h,4(1-h)/h^2)$. The smallest worst regret is

$$
ha-2h\sqrt{h\lambda_* a}+O_h(1).
$$

The blind coin costs $ha-h^2 n/(n-1)$ for large $n$. A fixed probe price adds at most a constant here. The gain grows as $\sqrt n$ even though its share of the work tends to zero.

**Construction.** Put $D=\lfloor 2\sqrt{h\lambda_* a}\rfloor$, $t=1-h-D/n$ and $\lambda=\min(h,4tn(n-1)/(H+1)^2)$. Group with probability $t$, use a uniform match test on two different positions with probability $\lambda$, and otherwise go direct. The test groups exactly on a match. These probabilities are valid for large $n$. For $j=n-k$ the pair-match probability $P$ satisfies

$$
1/k-1/(n-1)\le P\le j(j+1)/(n(n-1)).
$$

Indeed, class sizes $s_i$ give numerator $\sum_i s_i(s_i-1)$ over $n(n-1)$. It is smallest for sizes differing by at most one and largest for one class of size $j+1$ and all others singles, by moving units between any two sizes. Cauchy's inequality gives the displayed lower bound.

When direct is better, $(H-j)(t+\lambda P)\le Ht$ since $(H-j)(j+1)\le(H+1)^2/4$. When grouping is better,

$$
(a-k)(1-t-\lambda P)
\le Ht+D-hk-\lambda a/k+2\lambda
\le Ht+D-2\sqrt{h\lambda a}+2\lambda.
$$

Since $\lambda=\lambda_*+O_h(1/\sqrt n)$ the last bound is $Ht+O_h(1)$. The code rounds the subtracted radical down and falls back to the blind coin when its bound is better. This asymptotic plan can miss small improvements. At $n=8,H=2,c=1/2$ it takes that fallback, while the separate ticket rule above is optimal.

**Lower bound.** Shuffle and relabel each profile. As in the eight-job argument, pad the observations to two distinct positions. Simulate the padded policy on two different uniformly drawn names, then separately on one uniform name repeated twice. Call the grouping probabilities $t$ and $t+\lambda$. They apply to every profile, giving an average of $t+\lambda P$ even when one observation is impossible. Here $\lambda$ may be negative.

Assume regret at most $ha$, as larger regret suffices. All singles force $t\le1-h$. On balanced classes $P\le n/(k(n-1))$, by counting equal neighbors per position. Choosing $k$ nearest $\sqrt n$ forces $t\ge1-h-O_h(1/\sqrt n)$ since $(a-k)(1-t-\lambda P)\le ha$. Take one large class with $j$ nearest $H/2$. Then $P=h^2/4+O(1/n)$, so $(H-j)(t+\lambda P)\le ha$ gives $\lambda\le 4(1-h)/h^2+O_h(1/\sqrt n)$. Also $\lambda\le1-t$.

Finally compare all singles to balanced classes with $k$ nearest $\sqrt{\lambda_* a/h}$. Weight the two losses by $(a-k)/(n-k)$ and $H/(n-k)$ to cancel $t$. Their maximum is at least

$$
\frac{H(a-k)}{n-k}(1-\lambda P)
\ge ha-h^2k-ha\lambda_*/k-O_h(1).
$$

Substitution proves the lower bound. Some fixed batch costs at least its shuffle average.

</details>

<details>
<summary>A simpler guarantee when only callback counts matter</summary>

Take a uniform subset of $q\ge2$ positions. Group on a match and otherwise go direct. For multiplicities $s_1,\ldots,s_k$ the miss probability is

$$
P=\frac{[z^q]\prod_i(1+s_i z)}{\binom nq}
\le\frac{\binom kq(n/k)^q}{\binom nq}
\le\exp\left[-\binom q2(1/k-1/n)\right].
$$

The coefficient counts the ways to take at most one position per key. Averaging two sizes increases their product without changing their sum and cannot decrease the coefficient. Among real maximizers pick one with least variance, so all sizes are equal. For $q\le k$ the resulting ratio factors into $(1-j/k)/(1-j/n)$ for $j=0,\ldots,q-1$. Bound each by $e^{-j(1/k-1/n)}$. For $q>k$ a match is certain.

Relative to grouping, expected callbacks are $1+(n/k-1)P\le1+n/(e\binom q2)$ by maximizing $x e^{-x}$. For $q=\lceil\sqrt n\rceil$ and $n\ge2$ the ratio is at most $1+4/e$. This controls one cost component only. For example, with just one duplicate pair a sample still misses with probability $1-q(q-1)/(n(n-1))$.

</details>

<details>
<summary>Proof of the sampling guarantee and probability bound</summary>

For an intermediate budget, select positions independently with probability $p=q/(2n)$. If more than $q$ are selected, go direct before reading any keys. Write $u=1-p$, $d=\lfloor\log_9 n\rfloor$. For each key seen $x$ times add

$$
g(x)=1-(-u/p)^x\Pr\{\mathrm{Bin}(d,1-u^2)\ge x\}
$$

to an estimate of $k$. The binomial tail is computed exactly. Keep even negative terms in the sum. Unseen classes contribute zero. Group if the estimate plus $H$ is at most $n$.

First ignore overflow. For a class of size $s$, its sample count $X$ is binomial. The signed deficit $b_s=1-Eg(X)$ equals $u^s E[(-1)^J\binom{s-1}J]$ for $J\sim\mathrm{Bin}(d,1-u^2)$, by the alternating partial sum of binomial coefficients. Summing over $s$ gives

$$
\sum_{s\ge1} b_s z^{s-1}
=\frac{u^{d+1}}{1-uz}\left(\frac{u-z}{1-uz}\right)^d.
$$

Multiplying a series by the parenthesized factor cannot increase the sum of squares of its first $s$ coefficients. Start at $a=0$. For each input coefficient $x$, set $a'=x+ua$ and output $y=ua'-a$. This implements the factor, and $y^2+(1-u^2)a'^2=x^2+(1-u^2)a^2$. Sum and repeat $d$ times. Thus $|b_s|\le\sqrt{s}\,u^{d+1}$. Total absolute bias is at most $B=nu^{d+1}$.

The absolute contribution is bounded by $1+E[(u/p)^J]=1+[u(1+2u)]^d$. Class counts are independent and the expected number seen is at most $np$. The estimate has variance at most $V=np(1+[u(1+2u)]^d)^2$. Chebyshev bounds overflow by $2u/q$. A wrong choice costs at most the absolute estimation error unless overflow occurred. Consequently

$$
E[\text{regret}]\le B+\sqrt V+2nu/q.
$$

For a gap $G=|k+H-n|>B$, the wrong-route probability is at most $V/(G-B)^2+2u/q$. The bounds use the unconditional estimator. Conditioning on no overflow would lose independence.

Since $3^d\le\sqrt n$, the first two terms divided by $n$ are at most $(1+\sqrt2)e^{-q\log n/(2n\log9)}+\sqrt{p/n}$. The overflow term is $O(\log n/n)$ when $q\ge n/\log n$. For tiny budgets an independent grouping coin with probability $1-h$ already guarantees normalized regret at most $h(1-h)$.

</details>

<details>
<summary>Proof that adaptive probes cannot improve the rate</summary>

The idea is to build two random batches. Their short samples look alike because many moments of their unnormalized label weights agree. Yet their distinct counts land on opposite sides of the grouping threshold. We simulate sampling to avoid any assumption that the probes are fixed in advance.

Put $A=\max(1,q\log n/n)$, $L=\lceil\log n\rceil$, $M=16L^2$ and $Q=\lceil An/\log n\rceil$. Hence $A=o(\log n)$ and $Q\ge q$.

**Two hidden weight laws.** Use the positive nodes $1,2,16j^2$ for $1\le j\le L$. Set $w_0=1$ and $w_x=-\prod_{y>0,y\ne x} y/(y-x)$. Interpolation at zero gives $\sum w_x f(x)=0$ for every polynomial of degree at most $L+1$. Divide the positive and negative parts by their common mass $T$ to get two probability laws for $X$ with common mean $\mu$.

We have $1\le T\le3$, $1\le\mu\le4$. Indeed $w_2\le4/3$ by $\prod(1-2/(16j^2))\ge1-\sum 1/(8j^2)\ge3/4$. At $16j^2$ the other square nodes contribute absolute product $2(L!)^2/((L-j)!(L+j)!)\le2$, giving $|w_{16j^2}|\le4/(210j^4)$. Sum the positive weights and their first moments. The negative part omits zero.

The two expectations of $e^{-tX}$ differ by $F(t)/T$, where $F(t)=\sum w_x e^{-tx}$ is the probability that independent exponential waiting times, one of each positive rate $x$, sum to at most $t$. To see this, convolve one rate $y$ at a time. Each earlier coefficient gets multiplied by $y/(y-x)$, and the new one makes the coefficients sum to zero.

For $t$ of order $1/A$, $F(t)\ge\exp(-O(1/t))$. Take $R=\lceil1/(4t)\rceil=O_h(A)=o(L)$. The square rates beyond $R$ have total expected wait at most $t/4$, so with probability at least half they take at most $t/2$. Give each of the first $R+2$ waits time $t/(2R+4)$. Success probabilities are at least a constant times $(j/R)^2$ for the square rates and a constant times $t^2$ for each small rate. Multiply and use $R!\ge(R/e)^R$.

**Nearly identical observations.** Take $N=\lceil8192An\rceil$ labels with independent weights from one law. Let $S$ be their sum. Fill $m=\lfloor n\min(h,1-h)/2\rfloor$ slots independently with probabilities $X_i/S$, using any fallback at $S=0$. The remaining slots will be identical in both experiments. Conditional on weights, fresh adaptive probes of the random slots return independent labels. Remember the response to a repeated probe.

Simulate these labels by proposing uniformly from the $N$ labels, accepting proposal $i$ with probability $X_i/M$. In $8MQ$ attempts there are at least $Q$ successes with probability tending to one. Indeed $\mathrm{Var}(S)/N^2\le M\mu/N=o(1)$, so $S\ge N/2$ with high probability. The conditional mean number accepted is then at least $4Q$, so Chebyshev suffices. Each label receives at most $L$ proposals with high probability. Its mean is at most $L/32$ eventually, so a union bound costs at most $N(e/32)^L=o(1)$.

Condition only on proposal labels. For $r\le L$ visits, any given acceptance pattern with $a$ successes has probability $E[(X/M)^a(1-X/M)^{r-a}]$, identical by moment matching. Multiply over labels. Use a common fallback for shortages. Comparing separately to the unlimited stream of proposals gives a difference of $o(1)$ in the probability of any decision event.

**Different best routes.** Set $t=m/(N\mu)$, of order $1/A$. The distinct count in the random slots concentrates near $K=N E[1-e^{-tX}]$. The two centers differ by $NF(t)/T\ge n\exp(-O_h(A))=n^{1-o(1)}$. Here are details of the smaller errors. Conditional occupancy indicators have nonpositive covariance since $(1-a-b)^m\le(1-a)^m(1-b)^m$, so their sum has variance at most $m$. Its conditional mean differs from $\sum_i(1-e^{-tX_i})$ by at most

$$
|m-tS| + m\sum_i X_i^2/(2S^2),
$$

using $0\le e^{-a}-(1-a)\le a^2/2$ and telescoping powers. The second term is $O(\log^2 n)$ when $S\ge N/2$. Also $\mathrm{Var}(tS)\le t^2 MN\mu=O(n\log^2 n)$, and the exponential sum has variance at most $m$. Chebyshev makes every error negligible relative to the gap.

In the remaining slots use fresh labels disjoint from the random ones, with distinct count nearest to $(1-h)n$ minus the midpoint of the two centers. This fits because both centers lie in $[0,m]$. The best routes now differ with high probability. With equal prior odds, any decision errs with probability at least $1/2-o(1)$. Except on a vanishing event, a mistake costs at least a third of the gap. Averaging establishes the lower bound for some fixed batch.

</details>

<details>
<summary>Proof with a positive price per probe</summary>

A fixed positive price per probe adds at most that price times the budget. The upper bound with budget $\lceil 6n\log\log n/\log n\rceil$ gives the stated order for large $n$. Conversely use the lower construction with budget $\lfloor \gamma n\log\log n/\log n\rfloor$ for sufficiently small $\gamma>0$. Its gap is at least $n/(\log n)^{1/2}$ eventually, so it dominates this budget. The event of choosing direct within budget has nearly equal probabilities in both worlds. In the grouping world this event costs at least a third of the gap on typical inputs. In the direct world its complement costs either that much or the price of exhausting the budget. This covers adaptive stopping.

</details>

## Prior work and further checks

The number of distinct keys in a finite batch is the classical distinct elements problem. [Wu and Yang](https://arxiv.org/abs/1612.03375) analyze the sample complexity of estimating that count, including the small sampling fraction regime without replacement. Their [Theorem 1](https://arxiv.org/pdf/1612.03375) gives a related exponential upper bound for squared estimation error in a Poisson model. Here the decision is whether to pay a specific grouping cost, and the loss is excess work on the chosen route. The calculations above develop that decision model. We make no claim of priority.

The [fee calculation](review/README.md) gives the optimal rule for eight jobs with at most three probes as the price varies. An [independent finite two-probe calculation](review/PAIRS.md) and a [second argument for the sampling rate](review/SAMPLING.md) give further checks on the conclusions.
