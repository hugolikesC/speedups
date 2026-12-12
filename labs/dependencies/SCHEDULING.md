# List scheduling with a ready queue

Take a finite DAG on $m\ge1$ identical workers. Each job has a fixed nonnegative duration and runs once without preemption. Precedence is the only release constraint. Dispatch is instantaneous. Write $W$ for total **actual** work and $L$ for the longest path by actual duration. A **work-conserving** policy fills every available slot while jobs are ready. Its makespan $T$ satisfies, regardless of priority or estimation error,

$$
\max(W/m,L)\le T\le W/m+(1-1/m)L .
$$

This covers `fifo`, `critical` and `depth`. Moving newly ready children to the front in `depth` changes which job starts next while still filling every slot.

## Proof

Capacity and precedence give the lower bounds. From a job finishing at $T$, follow direct prerequisites backwards to a source, always choosing a latest-finishing prerequisite. Break ties arbitrarily. The resulting path has duration $P\le L$.

Before the source starts, and in every gap between consecutive path jobs, the next path job is ready. Hence all $m$ workers are busy throughout those $T-P$ units. During the other $P$ units, at least one worker runs a path job. Thus

$$
 W\ge m(T-P)+P,\qquad mT\le W+(m-1)L .
$$

Simultaneous completions and zero-duration jobs can require repeated dispatch at one tick. Each completion removes a job, so these events terminate without advancing time. The empty graph has $T=W=L=0$.

## Examples and limits

* **Optimality.** At four workers the integer lower bound for `pipeline` is 30 ticks. Nine 12-tick side jobs fit between a one-tick source and one-tick sink. Some worker must handle three or more, raising the bound to $1+3\cdot12+1=38$. Critical priority attains it. Run `python3 -B timeline.py --witness pipeline`.
* **Counterexample.** For two workers and independent durations $(3,2,2,3,2)$ in declaration order, FIFO assigns loads $3+3$ and $2+2+2$, attaining 6 ticks. With perfect estimates, critical priority starts both three-tick jobs first. The three remaining jobs take two rounds, finishing at tick 7.
* **Scope.** A level barrier can idle workers despite ready jobs. At four workers `straggler` has $W=36,L=20$, giving a ready-queue upper bound of 24 ticks. Levels take 32. Failures, dispatch delays and external waits are outside the model.

[timeline.py](timeline.py) compares the four timing baselines `serial`, `levels`, `fifo` and `critical`. The model omits object lifetimes and the within-batch completion order used by the memory-oriented `depth` policy. [test_timeline.py](test_timeline.py) checks the upper bound for `fifo` and `critical` on every fixture at five worker limits.
