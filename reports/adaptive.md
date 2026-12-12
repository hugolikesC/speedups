# One decision across unrelated kinds of work

Can a program speed up an ordinary function without knowing whether it parses a date, expands compressed bytes or computes a square root? It can sometimes avoid calling the function at all. A batch of 2,048 JSON records in this experiment had seven distinct values. Computing every total separately took 38.62 milliseconds. Computing totals with [AdaptiveMap](../speedups/adaptive.py) took 0.187 milliseconds. That is about 207 times as fast on this batch. An ordinary dictionary already got the job done in 0.199 milliseconds.

The distinction matters. Most of the gain came from eliminating duplicate work. The question for the selector is whether it can capture that gain on jobs that benefit and avoid paying the full overhead on jobs that do not.

## A workload that defeats a simple rule

Start a batch with 64 copies of the same number. Follow them with 100,000 distinct numbers and use the built-in absolute value function. A selector that assumes the beginning represents the whole batch can fill a dictionary with thousands of answers that are never needed again. That is exactly what the first prototype did. It ran about seven times slower than a plain map.

The revised version samples the cost of real calculations at the beginning. When the first group is very repetitive and the estimate is uncertain, it examines keys at three later locations. The operation itself never runs extra times to supply timing data. If the likely saving is too small, the remainder goes straight through a regular map. In the new run the selector chose the direct path in seven of seven trials for that misleading prefix. Its median was 0.979 milliseconds against 0.949 for the direct baseline.

## Results from the same code

Seven shuffled trials after one warmup used the same function for each competing method. Each method had to produce the complete ordered result. The inputs were synthetic and hashes were already warm. All reported comparisons used local inputs. There was no reuse across trials. The [raw measurements](../benchmarks/adaptive.json) include routes and skipped evaluations.

| Workload | Speed compared with direct mapping | Speed compared with best fixed method |
|---|---:|---:|
| JSON totals | 206.80× | 1.06× |
| Unicode labels | 32.79× | 1.48× |
| XML manifests | 29.46× | 1.00× |
| Large integer roots | 22.13× | 0.95× |
| Repeated compressed blocks | 18.66× | 1.04× |
| Timestamp parsing | 14.38× | 1.04× |
| Unique compressed blocks | 1.04× | 1.00× |
| Cheap unique values | 0.99× | 0.99× |

The fixed choices were ordinary mapping, grouping by dictionary and a fresh standard-library cache. The best was selected separately for each row after measuring all of them. Ratios close to one are inconclusive on a shared machine. Cheap work remained cheap with a plain map. The selector also missed a small advantage available to an explicit cache on the integer workload.

## What can transfer

The reusable part is the decision about whether to spend work looking for duplicate inputs. The function still has to be deterministic. Equal keys must represent interchangeable answers, and callers must be able to share the returned object. If a function performs a write or emits a separate event per call, skipping an evaluation would change the program. If every input is new, the first calculation of each value still needs to happen.

This is a practical technique for repeated work. No rule can promise a strict wall-time improvement on every possible call. A function returning a constant can already be cheaper than inspecting its arguments. More generally, any selector has a cost, and a sample cannot reveal an arbitrary future suffix. The [usage guide](../docs/adaptive.md) explains the key contract and how to reconsider the decision on bounded chunks.

Run `python3 -B benchmarks/adaptive.py` to repeat the experiment. All comparison methods and input generators are in the [benchmark source](../benchmarks/adaptive.py).
