# Faster batch packing under two resource limits

On 4,096 mixed jobs, the default packer reproduced all 1,993 batches of a direct first-fit scan in **6.943 ms of CPU time instead of 108.476 ms**, a **15.62× speedup**. It made the same decisions down to each job ID and the order inside each batch. An optimized best-fit alternative using two sorted indexes took 12.952 ms and used 2,084 batches. Against that alternative, the default ran **1.87× faster and saved 91 batches**.

The decision matters when opening a batch has a cost. Streaming next fit processed those jobs in 1.507 ms but opened 3,242 batches. If batches are almost free and input order must be preserved, that simpler choice can be better.

## What changes the cost

Each job has work and size demands. Each batch limits both resources and the number of jobs. Jobs with different lane labels stay separate. Sort by the larger fraction of a capacity the job uses. For each job, take the earliest batch with room. A direct implementation may test most earlier batches before placing one job.

The indexed version exploits the order twice. Among jobs dominated by work, work demands can only fall. A heap releases batches as they become eligible on that axis. A tree records how much size is available in each eligible batch and finds the earliest one that fits. A second index handles jobs dominated by size. Updating both preserves the exact rule in O(n log n) time and linear space.

The default also recognizes cheaper cases. It uses compact bit sets for moderate mixed workloads and places runs of identical weights in bulk. On two waves of complementary jobs, bulk placement cut 60.028 ms to 2.153 ms, **27.88×** the scan speed. Building a general index can lose. With only the count limit binding, forcing the sweep took 12.338 ms versus 2.443 ms scanning. The default recognized the case and took 1.851 ms. For 48 jobs the default and direct scan both took 0.047 ms.

## How good are the batches?

With at most two jobs per batch, this priority order and first fit **minimize the batch count**. The first job and its first eligible partner can always be included together in a maximum matching. Exchanging two pairs preserves feasibility by using the two resource inequalities separately. The argument also applies when no three jobs fit.

The [proof and counterexamples](GUARANTEES.md) give a sharp worst-case ratio of 5/3 at count three and a uniform factor of three as the count cap grows. In a constructed 3,456-job example, first fit used 34 batches. The optional `balanced` rule spread the sorted jobs cyclically over 12 batches in 1.528 ms. The count limit proves 12 optimal. If the proposed distribution violates any limit, this rule falls back to ordinary first fit.

## Timed scheduling and retries

For jobs with known durations and arrivals, a separate scheduler enforces rolling quotas and a concurrent seat limit. On 1,024 distinct seat demands, replacing a scan over seat classes with priority blocks reduced planner CPU from 34.120 to 11.184 ms for identical starts. **Elapsed job times are simulated.** A 192-job trace fell from 1,435 to 955 simulated ms. A three-job counterexample took 119 ms with eager scheduling and 110 ms under FIFO. The command-line default compares both.

An independent local retry test sent only missing IDs after deterministic omissions. It submitted 4,545 IDs versus 12,288 for whole-batch retries, with identical ordered results. This measures avoided work. Workers must tolerate repeated execution.

## Rerun

Use Python 3.10 or later, standard library only, from this directory.

~~~sh
python3 -B check.py
python3 -B bench.py --jobs 4096 --seed 90210 --repeats 3 --index-jobs 1024
~~~

[Recorded run](sample.txt) on CPython 3.15.3. Medians follow one warmup and three measured repetitions. Packing includes validation of input, sorting, index construction and output assembly. Input generation and independent result checks are outside the timer. These are synthetic inputs and local measurements. The [README](README.md) explains the input format and tradeoffs.
