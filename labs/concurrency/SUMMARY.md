# How many I/O jobs should run at once?

A device that accepts five concurrent reads can slow down when sixteen workers compete for it. Each refused read has to wait and try again. Doubling that wait after every refusal can leave a few workers retrying long after the device has spare capacity.

For a batch of 96 checksums, **adaptive admission took 57.927 ms**. Sixteen independent workers took 261.609 ms, or 4.52 times as long. The median number of refusals fell from 62 to five. Both strategies began each retry sequence with a 2 ms delay, capped the local delay at 250 ms and respected any longer wait requested by the device.

The choice of comparison matters. Four independent workers finished in 57.811 ms, effectively tied with adaptive admission. Five workers given the device limit in advance were fastest at 49.383 ms. A pool fixed at five took 53.758 ms. Serial execution took 250.716 ms. When the limit is stable and known, start with a simple worker loop at that width.

## How to read the timings

The device was synthetic. The clock measured real elapsed time on CPython 3.15.3. Each accepted operation waited 2 to 2.5 ms on the event loop and computed a SHA-256 digest on a short byte string. Each policy received the same requested delays for the same inputs. The device immediately declined excess attempts. Each job could try up to twelve times.

Nine policies ran nine times each in rotating order. All 7,776 output digests matched direct computation. Times and refusal counts are separate medians. Adaptive runs ranged from 57.1 to 196.3 ms. The clock included policy setup, dispatch, waits, retries, result delivery and shutdown. Input generation, device construction, starting the event loop and checking results were outside the timed region. Independent workers shared an iterator and created only a bounded number of tasks.

In a second run of the same experiment the adaptive pool took 62.387 ms, sixteen workers took 264.826 ms and five workers took 52.852 ms. The ratio against sixteen workers changed to 4.24×. Load, timer resolution and the cost of an actual refusal all affect the result.

## How admission works

The adaptive pool starts with four slots and may grow to sixteen. This run allowed up to 48 pending jobs at a time. At four slots, four successes earn a fifth. Five more earn a sixth. The first refusal halves the slot count, rounded down with a minimum of one. Older attempts still in flight may extend a common pause. They cannot cut the limit again or earn growth credit for the new group.

Only an explicit signal that retrying is safe puts a job back in the queue. The waiting job keeps its storage and releases its running slot. Ordinary failures are terminal. Cancellation retains the running slot until cleanup finishes. Separate rolling limits can cap starts and work units such as bytes. A completed read can refund unused reserved bytes. A weighted queue rotates among tenants and limits how many smaller jobs can pass a waiting large one.

## What direct execution saves

Creating and closing an empty pool on a running event loop cost 66 µs including one yield. That was the median of five batch averages over 256 pool lifetimes. Reuse an open pool for many jobs. When 96 operations simply returned their inputs without waiting, serial execution took 0.022 ms and adaptive admission took 2.978 ms. A loop can finish that work before scheduling pays for itself.

Run the local checks and comparisons from this directory with Python 3.10 or newer.

```sh
python3 -B check.py
python3 -B bench.py --mode setup --jobs 256 --repeats 5 --json
python3 -B bench.py --mode overhead --jobs 96 --repeats 5 --json
python3 -B bench.py --mode contention --jobs 96 --repeats 9 --max-attempts 12 --seed 17 --json
```

For a real filesystem example, run `python3 -B file_example.py`. The [timer simulations](README.md) use a logical clock to compare admission decisions while skipping actual waits. Use the wall-clock runs above to measure scheduling costs.