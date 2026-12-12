# Exact grouped sums across two independent periods

Given two descriptors, the problem is to aggregate an integer measure under a string label at each row. The index begins at zero. A label slot lasts $a$ rows and there are $p$ slots. A measure slot lasts $b$ rows and there are $q$ slots. Let $A=ap$ and $B=bq$. For a row count $N$, [sum_periodic](periodic.py) returns the same ordered dictionary as this loop.

~~~python
out = {}
for i in range(N):
    key = labels[(i // a) % p]
    value = amounts[(i // b) % q]
    out[key] = out.get(key, 0) + value
~~~

The widths need not be equal or coprime. Labels may repeat, amounts may be negative, and either pattern may be truncated at the end. The key order is first appearance. Zero totals remain present.

## A scalar sum with a Euclidean recurrence

Write $x_+=\max(x,0)$ and define

$$
K(n,h,m,c)=\sum_{i=0}^{n-1}\sum_{j\ge1}(hi+c-mj)_+.
$$

All arguments are nonnegative integers and $m>0$. Only finitely many summands are nonzero. The function `ramps` computes this using the following recurrence.

Write $h=um+r$ and $c=vm+z$, using Euclidean division. For $x=hi+c$, $y=ri+z$, and $d=ui+v$, the sum at row i exceeds the corresponding sum at y by

$$
dy+m d(d-1)/2=d(x+y-m)/2.
$$

To see this, remove the first d terms of the sum at x. The remaining terms match the sum at y after renumbering. Add this quadratic correction over i using $\sum i=n(n-1)/2$ and $\sum i^2=n(n-1)(2n-1)/6$. The remaining problem is $K(n,r,m,z)$.

For $n>0$, divide $r(n-1)+z=Tm+w$ with $0\le w<m$. If $T=0$ the remaining sum is zero. Otherwise $r>0$. Only $1\le j\le T$ can contribute. Reverse both axes by writing $i=n-1-e$ and $j=T-f$. The weight becomes $(mf+w-re)_+$. For $e\ge n$ it vanishes because even the last possible f gives $mf+w-re\le z-r-m<0$. Hence e may run from zero to infinity. Renumber e to start at one and interchange the sums. This proves

$$
K(n,r,m,z)=K(T,m,r,w+r).
$$

The new denominator is the Euclidean remainder. The loop uses a constant number of integer accumulators and $O(1+\log(1+\min(h,m)))$ iterations. Integer operations cost more as their operands grow.

## From scalar sums to group totals

Let $F(x)$ be the sum of the first x measure rows. Within each measure period value $v_0$ applies everywhere, with a change $v_j-v_{j-1}$ added on the suffix beginning at position $jb$ for each $j=1,\ldots,q-1$.

For a single measure suffix starting at offset t within each period, the count among the first x rows is

$$
\sum_{k\ge0}\left[(x-t-kB)_+-(x-B-kB)_+\right].
$$

The difference clips the contribution of that period to between zero and $B-t$. Write $N=LA+R$ with $0\le R<A$. Sum the displayed count at $x=iA+s$ over $0\le i<L$. It becomes

$$
K(L,A,B,s+B-t)-K(L,A,B,s).
$$

The second term is shared by all changes. The baseline contribution of the constant $v_0$ is $v_0(Ls+AL(L-1)/2)$. Combining this with all the changes computes the sum of $F(iA+s)$ over the L complete label periods.

If $R>0$, also add $F(LA+\min(s,R))$. This uses a single ordinary measure-pattern prefix lookup. Denote the resulting function by H. For label slot i, its total over all occurrences is exactly

$$
H((i+1)a)-H(ia).
$$

Both terms contain the same prefix before each occurrence, so subtraction isolates just the selected slot, including a partial last occurrence. Consecutive equal labels can skip their internal boundary. The last endpoint follows from $H(A)-H(0)=F(N)$. Accumulate repeated names in slot order.

There are at most $p$ distinct evaluated boundaries plus the known endpoint, and at most q scalar sums per boundary. The arithmetic route costs $O(pq(1+\log(1+\min(A,B))))$ integer operations and stores $O(p+q)$ integers or references including the output. It never allocates a joint period or one item per expanded row.

## Short periods and controls

The alternative `sweep` first folds whole joint periods of length $AB/\gcd(A,B)$. If the periods are coprime, each pair of residues occurs exactly once per joint period. Each pair of slots therefore coincides for $ab$ rows. In that case any complete periods are computed directly. Otherwise a single joint period can be walked once and multiplied by its repetition count. Only the final partial period then remains. Each walked label block costs one measure prefix lookup and a subtraction, regardless of its width.

The dispatcher estimates this number of label blocks and takes the sweep when it is small compared with the number of arithmetic boundary evaluations. The crossover is a heuristic. Both paths implement the same integer sum. For short or dense patterns an ordinary scan or a simple walk can be faster.

The [tests](grouped_tests.py) compare both paths directly with literal rows. Additional virtual cases use independent whole-period counts, reflection symmetry, short corrections at either side of a cut and scaling both widths by the same factor. The timing harness distinguishes materialized rows from tiny descriptors of virtual rows.

## A stronger independent control

[phase.py](phase.py) also exploits structure. For L complete label cycles it chooses a stride h using continued-fraction convergents of $A/B$. Write $hA=kB+d$ with small signed d. Group cycle indices into classes $r+ht$. For any boundary s,

$$
F((r+ht)A+s)=tk F(B)+F(rA+s+td).
$$

Extend the periodic prefix to negative integers by Euclidean division. The first term is independent of s and cancels between adjacent boundaries. Reverse the order of t when d is negative. For each residue the remaining prefix arguments advance by $|d|$. While they remain in the same measure slot, the prefix is affine and the whole stretch can be summed at once. A stretch crossing only one boundary uses one triangular correction for the change in slope. The algorithm chooses h to reduce the estimated number of stretches. Correctness is independent of that choice.

This control avoids row expansion and can beat the scalar recurrence for short or nearly aligned periods. It is included in the comparison alongside the simpler folded sweep. The [recorded run](bench.txt) gives both slower and faster outcomes for the Euclidean method.
