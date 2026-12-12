# What is a key read worth on eight jobs?

Direct execution costs eight callback units. Grouping costs two plus the number of distinct keys. Jobs with the same key give interchangeable results. Before selecting a route, a policy may read up to three keys at a fee $c\ge0$ each. Charge the reads as well as the extra work above the cheaper route. Average over the policy's randomness, then take the worst fixed batch.

The four actions below suffice for a minimax policy at **every fee** in this game. The certificate also gives the unrestricted optimum for $c\ge18/49$.

* **D** goes direct immediately.
* **G** groups immediately.
* **P** samples two positions and groups on a match.
* **T** samples up to three positions, stopping to group at the first match.

Both tests sample uniformly without replacement and go direct if every sampled key differs. Select one action using the following proportions.

| Fee per read | D | G | P | T | Worst expected regret |
|---|---:|---:|---:|---:|---:|
| 0 | 0 | 4/11 | 0 | 7/11 | 8/11 |
| 18/49 | 486/2341 | 1071/2341 | 0 | 784/2341 | 3006/2341 |
| 1/2 | 16/63 | 40/63 | 7/63 | 0 | 29/21 |
| 5/7 or higher | 2/7 | 5/7 | 0 | 0 | 10/7 |

The fee $18/49$ illustrates why tuning matters. The free-probe mixture now ties the best blind coin. Eight singles incur the full $8/11+(21/11)(18/49)=10/7$ since every test reads three keys. Retuning cuts worst regret to $3006/2341$, about 10% lower. The fee at which inspecting keys ceases to help is $5/7$.

Run the exact checks and query other prices with Python 3.10+ and its standard library.

~~~sh
python3 -B fees.py
python3 -B fees.py 1/5 3/8 7/10
~~~

## The upper and lower certificates

A profile lists the sizes of the key classes. For $k$ classes set $d=\max(6-k,0)$ and $g=\max(k-6,0)$. For $j=2,3$, sum the products of the sizes over all choices of $j$ classes and divide by $\binom{8}{j}$. Call these probabilities $a,b$. They give the chance of seeing distinct keys in two or three draws. The expected losses of the four actions are

$$
d,\quad g,\quad 2c+ad+(1-a)g,\quad (2+a)c+bd+(1-b)g.
$$

The last expression charges for a third read only when the first two differ. These symmetric actions depend on the profile alone. The script checks their mixture against all 22 profiles.

For the lower bound choose a profile at random, shuffle positions and assign the classes distinct names uniformly from eight names. The prior uses five profiles in this order.

$$
(8),\quad (4,4),\quad (3,3,2),\quad (2,2,2,2),\quad (1,1,1,1,1,1,1,1).
$$

Any match rules out the last profile, so grouping immediately has zero route loss under the prior. A repeated read can be answered from memory. Before the first match, fresh positions expose a random ordering of the multiset, even under adaptive selection. Names of new classes can be assigned from an independent uniform permutation as they appear.

Fix that permutation and the policy's coins. Follow its hypothetical path of distinct names. If it would eventually group even on this path, grouping now is at least as good. If it would go direct after zero or one read, going direct now suffices. A direct stop after two or three distinct observations gives P or T in distribution under the shuffle. This proves that the smallest prior risk among the four actions lower-bounds the worst expected regret of **any** allowed policy.

For example, at $c=18/49$ the prior weights are $(246,0,592,0,1503)/2341$. Its best actions have risk $3006/2341$, exactly matching the upper certificate.

## Checking all real fees

Let $r,s$ be the smaller roots of $U(c)=360-1029c+182c^2$ and $V(c)=80-172c+21c^2$, respectively. Both polynomials decrease up to $5/7$. The five boundaries are

$$
6/41,\quad 57/203,\quad r,\quad s,\quad 5/7.
$$

`weights` in [fees.py](fees.py) gives unnormalized policy weights $x$ and prior weights $y$ on each interval. They have common positive mass $m$. The exact risk is $2y_8/m$ where $y_8$ is the weight on eight singles. The script checks that no profile costs more against $x/m$ and no action costs less against $y/m$.

After clearing $m$, each inequality is polynomial of degree at most three. On each rational interval enclosing a phase, four equally spaced evaluations determine the whole polynomial. For values $a,b,c,d$ the cubic Bernstein coefficients are

$$
a,\quad (54b-27c-15a+6d)/18,\quad (54c-27b-15d+6a)/18,\quad d.
$$

Nonnegative coefficients suffice because the basis functions are nonnegative. Four inequalities change sign inside the enlarged intervals. The script verifies their exact identities with $U,-7U,56V,-V$ and uses the indicated root boundaries. Above $5/7$ the blind mixture stays fixed and a higher fee can only raise the cost of probing.

## Why additional reads cannot help at the higher prices

From $18/49$ onward the prior puts zero mass on four pairs. After three distinct observations only eight singles and the three-class profile can survive, with unnormalized weights $y_8$ and $9y_3/28$. The posterior expected route loss from going direct is at most the fee for one further read precisely when

$$
28c y_8 \ge 9(3-c)y_3.
$$

The script verifies this inequality over the stated range. Even a perfectly informative fourth read cannot improve that prior risk. A second check computes exact stopping costs by backward induction at selected fees. The bound concerns this work model and makes no timing prediction.

[The two-read formula](PAIRS.md) gives the finite optimum for arbitrary batch sizes. [The large-batch argument](SAMPLING.md) verifies the sampling rate for fixed fractional overhead.
