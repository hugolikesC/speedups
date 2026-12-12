# Guarantees for two-resource first fit

A job has positive work and size. Every job fits individually in a bin of
capacities $W,S$. A bin holds at most $c$ jobs. Jobs in different lanes
must go in separate bins. For each lane, normalize a job to $(x,y)$ by
dividing its two demands by $W,S$ respectively. Its priority is
$p=\max(x,y)$. Process jobs in **decreasing priority**, breaking ties by
input order. Place each in the first bin that can accept it, opening a bin
only when necessary.

The proofs concern this placement rule, implemented by `scan`, `sweep`
and `auto` in [packing.py](packing.py). They do not assume a particular
index for finding an eligible bin. The other placement rules can give
different packings.

## Results

Consider one lane with $n$ jobs. Let $b$ be the minimum bin count, $m$
the number used by first fit, and $\nu$ the maximum number of disjoint
feasible pairs. For any count cap $c\ge2$,

$$
 b\le m\le n-\nu\le \left\lceil\frac{cb}{2}\right\rceil,
 \qquad m\le 3b.
$$

* For $c=2$, first fit is optimal. The same holds at any larger cap if
  no feasible triple exists.
* For $c=3$, the sharp worst-case ratio is $5/3$.
* Over all count caps the sharp uniform constant is 3. The construction
  below has ratio $3-2/d$ with $d$ optimal bins and a growing count cap.

For $c=1$ the answer is $n$. An empty lane uses zero bins. With multiple
lanes, add the bounds **after** rounding within each lane. Constant ratio
bounds still hold for the sums.

## The first pair extends to a maximum matching

The compatibility graph has an edge between two jobs exactly when their
normalized sums fit both coordinates. Take the first remaining job $X$
and write $M=p_X$. Exchange the names of the axes if necessary so that
$x_X=M$. A second job $Y$ in the first bin is the earliest compatible job,
so $p_Y$ is maximal among all partners of $X$. If $X$ has no partner,
it is an isolated vertex.

Suppose a maximum matching pairs $X$ with $Z$ and $Y$ with $P$. Replace
these two edges by $XY$ and $ZP$. Work fits because $x_P\le x_X$ and
$x_X+x_Z\le1$. For size, there are two cases.

1. If $y_Y=p_Y$, then $y_Z\le p_Z\le p_Y=y_Y$. The pair $YP$ fits.
2. Otherwise $x_Y=p_Y$, so $y_Z\le p_Z\le x_Y\le 1-M$, while
   $y_P\le M$.

Either case gives $y_Z+y_P\le1$. If just one of $X,Y$ was matched, replace
that edge by $XY$. If both were free, adding $XY$ would increase the
matching. Thus some maximum matching always includes the chosen pair.
The argument allows ties and unequal capacities.

## Removing a bin

Delete the jobs of the first bin, keeping the order of the rest.
Rerunning first fit on the remaining jobs reproduces the other bins.
Indeed, each of these jobs was refused by the first bin and encounters
the same earlier placements in all the other bins, by induction in
processing order.

If the deleted bin was a singleton, the matching number stays unchanged.
Otherwise its first two jobs can occur together in a maximum matching.
Deleting these two removes one matching edge. Each of the $t$ extra jobs
in that bin can remove at most one further edge. Inducting on the number
of jobs gives

$$
 m\le1+(n-2-t)-(\nu-1-t)=n-\nu.
$$

For a singleton the same induction gives $1+(n-1)-\nu=n-\nu$.
A packing limited to pairs needs at least $n-\nu$ bins, and a maximum
matching plus the unmatched singletons attains this count. This proves
optimality for $c=2$ and whenever triples are infeasible.

The sort matters. With capacities $(10,10)$ and any $c\ge2$, unsorted
first fit on $(2,2),(2,2),(7,7),(7,7)$ makes three bins. Two mixed pairs
are feasible.

## Pairing the odd leftovers

Fix an optimal packing, and let $s$ be its number of singletons. A job
is light if its two normalized coordinates are at most $1/2$. In any bin
there are at most two non-light jobs, since each uses more than half of one
axis and two such jobs cannot share that axis.

In every nonsingleton bin of odd cardinality, reserve one light job.
Pair the other jobs inside their bins, including all jobs from even bins.
Any two reserved jobs fit together. Pairing those across bins in the same
lane gives at least $\lfloor(n-s)/2\rfloor$ disjoint pairs. Consequently

$$
 n-\nu\le\left\lceil\frac{n+s}{2}\right\rceil
 \le\left\lceil\frac{cb}{2}\right\rceil,
$$

because $n+s\le c(b-s)+2s\le cb$. At $c=3$, even $b$ gives ratio at
most $3/2$. Odd $b\ge3$ gives at most $3/2+1/(2b)\le5/3$. When $b=1$
the whole list fits in one bin.

## Two failures at count three

Both examples use capacities $(10,10)$.

**Five jobs with distinct priorities.** In the displayed order take
$X=(8,1)$, $Y=(1,7)$, $Z=(1,5)$, $P=(1,4)$, $Q=(2,3)$. The rule gives
$XY$, $ZP$, $Q$. An optimal packing is $XZP$, $YQ$. Five is minimal.
For at most four jobs the pairing bound gives optimality whenever some
optimal packing uses only pairs and singletons. The only other cases
are a single bin and a triple with a singleton. In the latter case, if
the singleton can pair with a triple member, the other two members also
form a pair. Otherwise first fit keeps the singleton separate and the
triple together.

**The sharp ratio.** Number these nine jobs from 1 in input order.

| Jobs | First | Second | Third |
|---|---:|---:|---:|
| 1–3 | (5,2) | (4,3) | (1,5) |
| 4–6 | (3,1) | (4,2) | (3,7) |
| 7–9 | (4,1) | (1,5) | (5,4) |

Each row fits in a bin and count forces at least three bins. Stable
ordering gives first-fit bins $(6,1)$, $(3,8)$, $(9,2)$, $(5,7)$ and
$(4)$. This attains $5/3$. Two copies in separate lanes give ten bins
with optimum six, exceeding the nine from a single global ceiling.

## A bound uniform in the count cap

Let $t$ be the priority of the job opening the last bin. Look at the
instant just before its placement. Among the $m-1$ existing bins let
$f$ be full by count. The total normalized work plus size of all jobs
is at most $2b$.

**If $t\le1/3$**, every earlier bin that still has a count slot has
normalized load greater than $1-t$ on at least one axis. Otherwise the
new job would fit. Each count-full bin has total load at least $ct$
because its jobs preceded this one. Including the new job itself gives

$$
 2b\ge (m-1-f)(1-t)+fct+t.
$$

When $ct\ge1-t$, this implies $(m-1)(1-t)<2b$, so $m-1<3b$.
When $ct<1-t$, use $f\le b$ to obtain

$$
 (m-1)(1-t)\le b\bigl(3-(c+1)t\bigr)-t <3b(1-t).
$$

Here $c\ge2$ and $t>0$. In both cases integrality gives $m\le3b$.

**If $t>1/3$**, each job through this opening uses more than one third
of some axis. An optimal bin contains at most four such jobs, at most
two charged to each axis. Among the earlier bins let $a$ be singletons
at this instant. Their jobs are pairwise incompatible, since the later
one could otherwise have entered the earlier one's bin. Thus $a\le b$.
The processed prefix, including the last opener, has at least
$2(m-1)-a+1$ jobs and at most $4b$. This gives $m\le(5b+1)/2\le3b$.

## A family approaching three

For any integer $d\ge2$, put $c=2d^2$, $p=d+1$, $L=pc$, and give each
axis capacity $dL$. All jobs are in one lane.

| Type | Work | Size | Multiplicity |
|---|---:|---:|---:|
| A | $L$ | 1 | $d(d-1)$ |
| B | 1 | $L-1$ | $d(d-1)$ |
| F | $p$ | $p$ | $d(c-2d+2)$ |

The priorities strictly order the three types A, B, F. Each A bin holds
$d$ jobs and saturates work. Each B bin holds $d$ jobs and leaves just
$d<p$ units of size. Fillers cannot enter either kind. They pack $c$ to
a bin except for the last group of $2d$. Hence

$$
 m=2(d-1)+\left\lceil\frac{d(c-2d+2)}{c}\right\rceil=3d-2.
$$

There are $dc$ jobs. An optimum packs $d-1$ A, $d-1$ B and $c-2d+2$
fillers in each of $d$ bins. Its per-bin work is
$dL-(d-1)(2p-1)$ and its size is $dL-2p(d-1)$, both within capacity.
The count lower bound proves optimality. As $d$ grows, the ratio tends
to 3. This family varies the count cap.

The optional `balanced` placement tries to distribute this sorted list
cyclically over the volume lower bound of $d$ bins. Each type occurs a
multiple of $d$ times, so the columns reproduce the optimum above.
On general inputs it accepts a cyclic distribution only when all limits
hold. Otherwise it returns the original first-fit placement. This preserves
the upper bounds. The example of a ratio approaching three applies to the
first-fit rule alone.

## Reproduction

Run `python3 -B -m unittest test_guarantees` in this directory. The
[checks](test_guarantees.py) verify the two count-three examples, the
separate-lane ceiling, the effect of input order and finite members of the
asymptotic family against all three first-fit implementations. The formulas
above prove the guarantees for arbitrary finite inputs.
