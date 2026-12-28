# Should I use the plan or keep my current function?

The [single-file example](payback.py) compares a shop's label cleanup function with the [stream planner](../docs/streams.md). It includes setup, training and validation. It returns the original function itself when a projected saving falls short. There is no per-call dispatch on that route.

Install [Speedups 0.19.0](https://github.com/hugolikesC/speedups/releases/tag/v0.19.0) or use a source checkout. From the repository root run the following commands.

~~~sh
python3 -B -m examples.payback --cycles 1
python3 -B -m examples.payback --cycles 500
python3 -B -m examples.check_payback
~~~

With only the wheel installed, download [payback.py](https://raw.githubusercontent.com/hugolikesC/speedups/main/examples/payback.py) and run `python3 payback.py --cycles 500`. No compiler or optional dependency is needed.

## What the numbers mean

One cycle covers two jobs. One has short batches with many distinct labels. The other has long batches with repeated labels. Each job has four batches. The script trains on different jobs, checks both complete outputs, then measures eight calls per method per validation job, alternating which method runs first. A disagreement stops the trial. The final check uses a third batch size.

Each method's projected time per cycle is the sum of its two medians. The first winning cycle is the smallest positive integer for which the saving exceeds setup plus validation. A tie keeps the original. A plan with no per-cycle saving never repays the trial at that mix. The script calculates a projection without running the requested number of cycles. The number can change between runs. Small timing differences are weak evidence.

The extra charge includes preparing the plan, importing the accelerator inside `prepare` if necessary, making training inputs and running all warm-ups, checks and timed calls through validation. Interpreter startup, preparing the two validation jobs, presenting the results and the last correctness check are outside it. This is a conservative estimate of whether undertaking the trial was worthwhile. If you have already paid those costs, compare the per-cycle times when deciding how to use an existing plan.

## Try your own implementation

1. Supply `direct(job)`, the function you would call without the library. Use deterministic functions, stable inputs and fresh state for each independent job.
2. Supply `prepare()` that returns a callable plan. Build it from representative training inputs. Include preparation that only the accelerated code needs. A [whole-job tuner](../docs/tuning.md) also works here.
3. Supply a nonempty set of separate validation jobs with a representative frequency mix, plus `check(expected, actual)` that raises on any unacceptable difference. Compare types and ordering as well as values. The sample checker expects nested tuples of plain strings.
4. Use `plan, costs = compare(direct, prepare, jobs, check)` and `run = costs.choose(direct, plan, cycles)`. The name display in `main` is specific to the Speedups tuner. Replace it when using another callable.
5. Test the returned function on additional fresh jobs before deployment. Recheck when the application, interpreter, hardware or traffic changes. An observed saving on one validation mix gives no guarantee on the next.

The [paired study](../benchmarks/accelerator/baseline/README.md) used a different protocol and workloads. Its projections exclude validation. Do not pool the results with timings from this example.
