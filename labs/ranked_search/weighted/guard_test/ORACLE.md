# Small exact oracle for guarded search

Use [oracle.py](oracle.py) on small instances. It accepts positive integer
costs, a nonempty family of full permutations of IDs starting at zero,
and an integer or `Fraction` cap at least one. The first order is the
favorite. No extra order is assumed. Run `python3 -B check.py` with
Python 3.10+ and the standard library.

```python
from fractions import Fraction
from oracle import oracle

print(oracle([2, 1, 1], [[0, 1, 2], [1, 2, 0]], Fraction(5, 4)))
# (Fraction(3, 1), Fraction(2, 1))
```

Let $p_i$ be cost, $f_i$ favorite completion, and $d_i$ earliest solo
completion. The first answer minimizes $\beta$ over all single orders
with every $C_i\le\min(\alpha f_i,\beta d_i)$. The second minimizes it
over lotteries with every **expected** completion under those limits.
An individual draw may exceed the favorite cap. A hit set fixed in
advance finishes no later than any one of its singleton hits. Apply
that argument separately to its earliest favorite and earliest solo
hit. A miss charges the whole universe. Empty inputs use factor one.

## An independent finite calculation

For the first answer enumerate all $n!$ orders. For the second define

$$
g(A)=\tfrac12\left((\sum_{i\in A}p_i)^2+\sum_{i\in A}p_i^2\right),
\quad F(A)=\sum_{i\in A}p_i f_i,\quad D(A)=\sum_{i\in A}p_i d_i.
$$

A cap vector $c$ dominates some lottery mean exactly when every subset
satisfies $\sum_{i\in A}p_i c_i\ge g(A)$. Necessity follows by placing
$A$ first and expanding the pair products. To see sufficiency, suppose
$c$ lies outside the convex hull of completion vectors plus the positive
orthant. Strict separation gives weights $w$ with $w\cdot c$ below
every attainable weighted sum. The orthant forces $w\ge0$. Sort the
ratios $u_i=w_i/p_i$ in decreasing order and take $u_{n+1}=0$. Then

$$
w\cdot c=\sum_{j=1}^n(u_j-u_{j+1})\sum_{i=1}^j p_i c_i
\ge\sum_{j=1}^n(u_j-u_{j+1})g(\{1,\ldots,j\}).
$$

The right side is attained by that sorted order, a contradiction.

Substitute $c_i=\min(\alpha f_i,\beta d_i)$. The sum of these weighted
minima is the minimum over all choices of which cap to use for each ID.
The all-favorite choice always satisfies the inequality. Thus the answer
for a nonempty universe is

$$
\max_{\varnothing\ne T\subseteq A}
\frac{g(A)-\alpha F(A\setminus T)}{D(T)}.
$$

Here $A$ ranges over all subsets. The implementation enumerates the
three roles outside, favorite and best, using $O(3^n)$ arithmetic work
and $O(2^n)$ storage. It uses integer cross products throughout.

## Boundaries and failed mixtures

At $\alpha=1$, total weighted completion is fixed at $g(\mathrm{all})$.
Every expected favorite inequality must be tight. Its first block must
therefore appear first almost surely, and induction fixes the whole
favorite. The two factors equal $\max_i f_i/d_i$. Once $\alpha$ reaches
a model's unconstrained optimum, the guard is redundant because $d_i\le f_i$.
It can become redundant sooner. With costs $(10,1,1)$ and orders ABC,
BAC, CAB, the factors drop from $(12,31/20)$ at $1199/1000$ to $(2,3/2)$
at $6/5$. Now A can finish last and B and C can share first place equally.

For opposite two-block orders with costs $(a,b)$ in favorite order,
put probability $x$ on the reverse. The two solo ratios are
$1+xb/a$ and $1+(1-x)a/b$. Only the first favorite cap can bind.
The best $x$ is the smaller of $a^2/(a^2+b^2)$ and $(\alpha-1)a/b$.
The deterministic choice restricts $x$ to zero or one.

For the example above, name the orders ABC and BCA. The guard forces
A first in a deterministic order, giving factor 3. In expectation
$2E[C_A]+E[C_B]\ge7$ and $E[C_A]\le5/2$ force factor at least 2.
Half ABC and half BAC attains it. Mixing just the supplied orders
permits at most one quarter BCA and costs at least $5/2$ at B.
Every unconstrained optimum has means $(22/7,11/7,22/7)$ by the tight
full-set bound. Mixing such an optimum with the favorite allows at
most $7/16$ weight on that optimum, leaving B at least $19/8$.

Even **two arbitrary orders** can be insufficient. With unit costs,
ABC, BCA, CAB and $\alpha=3/2$, the total completion 6 forces
$\beta\ge9/4$. Weights $(1/4,1/2,1/4)$ on ABC, ACB, BCA attain means
$(3/2,9/4,9/4)$. Two orders attaining those means would have to put A
first in one and second or last in the other. Second forces half weights,
impossible for quarters. Last forces weight $1/4$ there, leaving whichever
block was second in the first order with mean at most 2.

[check.py](check.py) checks [34 saved vectors](vectors.json), 648 two-block
parameter choices and 60 seeded families. For up to three blocks it also
solves small primal games by exact vertex enumeration. The weighted
completion hyperplane permits support of size at most $n$ by Carathéodory.
For each support of size $k$, the test solves total mass one and $k$
active cap equations in the probabilities and $\beta$. Zero weights
are covered by smaller supports. It checks all inequalities directly.
The best two-order value in the last example is $7/3$.
