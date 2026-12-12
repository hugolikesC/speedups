# A family requiring exactly n + 1 scans

The [guarded solver](guarded.py) starts the expected-work calculation with the best-order factor $x=1$. A scan either certifies feasibility or jumps to the root of a most violated constraint. The count here includes the final feasibility scan and excludes input preparation and lottery construction.

**For each $n \ge 2$ the solver can require exactly $n+1$ scans.** The example has a fixed favorite cap and total cost exponential in $n$. It also shows why logarithmically many scans in the total cost may be necessary.

## Why the count cannot be larger

For costs $p_i$, favorite completion times $f_i$, best completion times $d_i$ and favorite cap $\alpha$, write

$$
w(S)=\sum_{i\in S}p_i,\quad
g(S)=\frac{w(S)^2+\sum_{i\in S}p_i^2}{2},\quad
\ell_i(x)=\min(\alpha f_i,x d_i).
$$

The gap of a subset is $h_x(S)=g(S)-\sum_{i\in S}p_i\ell_i(x)$. Include the empty set to allow zero gap. For a maximizing set, removing a member shows $\ell_i(x)\le w(S)$ for every member. Adding a nonmember shows $\ell_j(x)\ge w(S)+p_j$ for every nonmember. This makes every maximizing set a prefix of the merged deadline order. The scan keeps the first maximizing prefix when the maximum is positive.

Let $A$ and $B$ be these prefixes at successive positive scans $x<x'$. The difference

$$
h_x(A\cup B)+h_{x'}(A\cap B)-h_x(A)-h_{x'}(B)
$$

equals

$$
w(A\setminus B)w(B\setminus A)
 +\sum_{i\in B\setminus A}p_i(\ell_i(x')-\ell_i(x))\ge0.
$$

Optimality makes the difference nonpositive, so it is zero. In particular $A\cap B$ also maximizes at $x'$. Since the first such prefix was chosen, $B\subseteq A$.

The subset charged to the best order consists of the selected jobs with $xd_i<\alpha f_i$. Ties go to the favorite. This subset can only shrink. Its slope magnitude $D=\sum p_i d_i$ is positive at any violation, since the favorite by itself meets its cap. If the maximum gap is $H$, the jump is $x'=x+H/D$. The next maximizing line, with slope magnitude $D'$, had value at most $H$ at $x$. Its new positive value satisfies

$$
0<H'\le H(1-D'/D).
$$

Thus $D'<D$, so the best-order subset loses at least one job between positive scans. There are at most $n$ positive scans and one final scan.

## An input attaining the count

Number jobs from one in this proof. Let

$$
p_1=p_2=1,\qquad p_j=5\cdot 4^{j-3}\quad(j\ge3).
$$

Use all cyclic rotations of the listed order, with the listed order first. Each job heads an order, so $d_j=p_j$. Set $W_0=0$. Write $W_j=\sum_{i\le j}p_i$ and $Q_j=\sum_{i\le j}p_i^2$. Then $f_j=W_j$ and $W_n=(5\cdot4^{n-2}+1)/3$. Take $\alpha=29/20$.

While $x\le\alpha$, every deadline equals $xp_j$. Passing from prefix $j-1$ to prefix $j$ increases the gap by

$$
p_j^2(t_j-(x-1)),\qquad t_j=W_{j-1}/p_j.
$$

Here $t_1=0$, $t_2=1$ and $t_j=1/3+1/(3p_j)$ for $j\ge3$. The root of the prefix-$j$ line is $1+r_j$, where

$$
r_j=\frac{W_j^2-Q_j}{2Q_j}
    =t_j+\frac{Q_{j-1}}{Q_j}(r_{j-1}-t_j)\quad(j\ge2).
$$

We have $r_1=0$, $r_2=1/2$, and $t_j<r_j<t_{j-1}$ for $j\ge3$. For the first two cases use $r_3=11/27$ and $r_4=151/427$. For $j\ge5$, use induction with

$$
Q_{j-1}/Q_j\le t_j^2<1/5,\qquad
t_{j-2}-t_j=5(t_{j-1}-t_j).
$$

These give $0<r_j-t_j<(t_{j-2}-t_j)/5=t_{j-1}-t_j$, closing the induction.

The first scan maximizes at the full prefix. After the jump to $1+r_j$ for $j\ge3$, the marginal gaps are positive from job two through $j-1$ and negative thereafter. The gap at $j$ is zero, hence the gap at $j-1$ is positive and maximal. All these intermediate jump values are at most $1+r_3=38/27<\alpha$. The positive scans therefore visit prefix sizes $n,n-1,\ldots,2$ and jump to $3/2$.

At $x=3/2$ only the first job switches to the favorite. For all other jobs $\alpha W_j/p_j\ge4\alpha/3>31/20$. The two-job gap is now $3-\alpha-x=1/20$. Every subsequent marginal gap is negative. Only job two contributes to the slope of this violating line, so the next jump is to $31/20$. The two-job gap vanishes and no other prefix violates its bound. This adds one positive scan and one final scan to the first $n-1$ positive scans.

For $n=2$ the scanned values are exactly $1,3/2,31/20$. Raising the cap to $3/2$ makes the scan at $3/2$ final for every size, giving exactly $n$ scans.

## Independent checks

Run `python3 -B check_scans.py` from this directory, or add `--quick`. [The script](check_scans.py) enumerates permutations for the deterministic optimum and all three-way assignments of jobs to the excluded, favorite and best sets for the randomized optimum on small inputs. It checks caps at and immediately around exact breakpoints, the lottery support and means, nested violations, and the sharp family through $n=128$ in the full run.
