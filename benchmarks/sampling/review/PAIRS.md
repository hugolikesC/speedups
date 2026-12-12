# The exact two-read problem

Suppose the direct route costs $n$ and grouping costs $k+H$ for $k$ distinct keys. A policy reads at most two keys before choosing, at price $c\ge0$ per read. It minimizes worst expected excess over the cheaper route on a fixed batch. The following formula gives an independent finite check on the large-batch expansion.

Run `python3 -B pairs.py` or use the exact planner on a small instance. Its upper envelope uses $O(n^2)$ rational lines.

~~~python
from fractions import Fraction
from pairs import plan
t, x, risk = plan(8, 2, Fraction(1, 2))
assert (t, x, risk) == (Fraction(40, 63), Fraction(1, 9), Fraction(29, 21))
~~~

Group immediately with probability $t$. With probability $x$ sample a uniform pair without replacement and group exactly on a match. Otherwise go direct.

## Reducing the policy space

Assume $0<H<n-1$. The other cases have a dominant route. Shuffle any fixed multiplicity profile and assign its classes names uniformly without replacement from the same $n$ names. Pad the observations to two fresh positions if necessary. Given a mismatch or a match, the two labels are uniform over distinct pairs or repeated names respectively.

Let $t$ and $t+x$ be the resulting grouping probabilities. These conditional experiments can be simulated even on a profile where one event has probability zero. Couple the same first name and private coins in both experiments. Outputs can differ only if the policy actually reads two distinct positions. Its expected fees therefore exceed or equal $2c|x|$ on every shuffled profile. When $x<0$, the all-equal and all-distinct risks alone are at least as bad in the worst case as the blind coin with grouping probability $t$. For $x\ge0$ the mixture above reproduces the shuffled route losses with fee $2cx$ on every fixed input.

## Eliminating the immediate grouping probability

Put $a=n-H$. For each $k<a$, let $A_k=a-k$ and $b_k$ be the smallest pair-match probability over profiles with $k$ keys. This is attained by sizes differing by at most one. For $j<H$ with $n-j$ keys, put $B_j=H-j$ and $d_j=j(j+1)/(n(n-1))$, the largest match probability. These extrema follow by moving one unit between class sizes in $\sum_i s_i(s_i-1)$.

At fixed $x\in[0,1]$ a route loss bound $r$ is feasible precisely when $0\le t\le1-x$ and

$$
1-xb_k-r/A_k\le t\le r/B_j-xd_j
$$

can hold simultaneously for all $k,j$. Comparing each lower to each upper endpoint gives the least such $r$,

$$
\rho(x)=\max_{k,j}\left\{A_k x(1-b_k),\ B_j x d_j,\
\frac{A_kB_j}{A_k+B_j}(1+x(d_j-b_k))\right\}.
$$

Minimize $\rho(x)+2cx$ on $[0,1]$. Its slopes increase, so the first nonnegative slope or the right endpoint gives a minimizer. At zero only the mixed constraint $k=1,j=0$ is active. It has value $v=H(n-1-H)/(n-1)$ and slope $-v$. Therefore testing helps exactly for $2c<v$. This conclusion holds even with a higher cap. Put prior probability $(n-1-H)/(n-1)$ on all singles and the rest on one class. The first name reveals nothing. Either an immediate action costs $v$ on average or a second read costs at least $2c$ in total fees.

## The square-root saving

Fix $h=H/n$ strictly between zero and one and put $\ell=\min(h,4(1-h)/h^2)$. Consider any $x$ with $\rho(x)\le ha$. At $k$ nearest $\sqrt n$, balanced sizes give $b_k\le n/[k(n-1)]$. The first constraint forces $x\le h+O_h(n^{-1/2})$. With the same $k$ and $j$ nearest $H/2$, the mixed coefficient is $ha/(2-h)+O_h(\sqrt n)$ and $d_j=h^2/4+O_h(1/n)$. Hence $x\le\ell+O_h(n^{-1/2})$.

Now take $j=0$ and $k$ nearest $\sqrt{\ell a/h}$. The mixed coefficient is exactly $ha-h^2k-h^2k^2/(n-k)$. Multiplying by $1-xb_k$ gives a lower bound $ha-h^2k-ha\ell/k-O_h(1)$.

For the upper bound use $D=2\sqrt{h\ell a}$, $t=1-h-D/n$ and $x=\min(h,4tn(n-1)/(H+1)^2)$, valid for large $n$. On the direct side $(H-j)(j+1)\le(H+1)^2/4$ bounds risk by $Ht$. On the grouping side $b_k\ge1/k-1/(n-1)$ gives

$$
A_k(1-t-xb_k)\le Ht+D-hk-xa/k+2x\le Ht+D-2\sqrt{hxa}+2x.
$$

Here $x=\ell+O_h(n^{-1/2})$. Thus both bounds give the same minimax expansion, including any fixed fee,

$$
ha-2h\sqrt{h\ell a}+O_{h,c}(1).
$$

The square-root term is an additive saving in modeled work. Its fraction of the direct cost tends to zero.
