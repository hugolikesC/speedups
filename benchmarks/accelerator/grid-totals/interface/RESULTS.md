# What does the first checked grid total cost?

[Protocol](PLAN.md) · [Arithmetic comparison](../RESULTS.md) · [Measurements](measurements) · [Timing code](time_call.py)

On 24 additional grids of 640 × 480, ordinary application loops took 144.3× and 110.5× as long as the checked function with the interpreter running. Summing one whole column at a time took 10.25× and 9.28× as long. Both comparisons cleared the requirements for integration.

## From process launch

Each ratio compares totals of the 24 per-application medians. A ratio above one favors the grid function. A recommendation requires at least 1.10× in all four launch comparisons.

| Dimensions | Control | Empty first | Empty second | Prepared first | Prepared second | Meets launch rule |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 3 × 4 | loop | 0.993× | 0.970× | 0.998× | 0.971× | No |
| 3 × 4 | columns | 0.989× | 0.969× | 1.013× | 0.976× | No |
| 640 × 480 | loop | 1.099× | 1.046× | 1.225× | 1.149× | No |
| 640 × 480 | columns | 0.972× | 0.968× | 0.945× | 0.939× | No |
| 100,000 × 120,000 | columns | 2.831× | 2.876× | 4.191× | 4.852× | Yes |

## Individual results

Pass one used CPython 3.13.18 on an Apple Silicon Mac. Pass two used 3.15.3 on that machine with job and method orders reversed. The times are means of 24 medians. For each problem we ran seven blocks for calls and three for each launch setting. Low and high give the range of individual ratios. The win counts belong to the checked function.

| Pass | Boundary | Grid | Control | Control time | Checked time | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | call µs | 3 × 4 | loop | 2.088 | 7.326 | 0.285× | 0 / 0 / 24 | 0.131× | 0.434× |
| 1 | call µs | 3 × 4 | columns | 3.868 | 7.326 | 0.528× | 0 / 0 / 24 | 0.366× | 0.595× |
| 1 | call µs | 640 × 480 | loop | 13,374.050 | 92.653 | 144.346× | 24 / 0 / 0 | 52.514× | 740.365× |
| 1 | call µs | 640 × 480 | columns | 949.774 | 92.653 | 10.251× | 24 / 0 / 0 | 5.529× | 16.257× |
| 1 | call µs | 100,000 × 120,000 | columns | 184,224.111 | 173.162 | 1063.886× | 24 / 0 / 0 | 762.416× | 1681.433× |
| 1 | empty ms | 3 × 4 | loop | 84.926 | 85.538 | 0.993× | 11 / 0 / 13 | 0.822× | 1.117× |
| 1 | empty ms | 3 × 4 | columns | 84.580 | 85.538 | 0.989× | 10 / 0 / 14 | 0.918× | 1.063× |
| 1 | empty ms | 640 × 480 | loop | 98.113 | 89.248 | 1.099× | 21 / 0 / 3 | 0.947× | 1.577× |
| 1 | empty ms | 640 × 480 | columns | 86.755 | 89.248 | 0.972× | 7 / 0 / 17 | 0.864× | 1.107× |
| 1 | empty ms | 100,000 × 120,000 | columns | 261.074 | 92.216 | 2.831× | 24 / 0 / 0 | 2.147× | 3.383× |
| 1 | prepared ms | 3 × 4 | loop | 48.969 | 49.047 | 0.998× | 15 / 0 / 9 | 0.846× | 1.067× |
| 1 | prepared ms | 3 × 4 | columns | 49.662 | 49.047 | 1.013× | 15 / 0 / 9 | 0.888× | 1.197× |
| 1 | prepared ms | 640 × 480 | loop | 64.488 | 52.649 | 1.225× | 22 / 0 / 2 | 0.972× | 2.211× |
| 1 | prepared ms | 640 × 480 | columns | 49.768 | 52.649 | 0.945× | 5 / 0 / 19 | 0.841× | 1.028× |
| 1 | prepared ms | 100,000 × 120,000 | columns | 272.781 | 65.080 | 4.191× | 24 / 0 / 0 | 2.925× | 5.754× |
| 2 | call µs | 3 × 4 | loop | 2.040 | 7.172 | 0.284× | 0 / 0 / 24 | 0.149× | 0.433× |
| 2 | call µs | 3 × 4 | columns | 3.510 | 7.172 | 0.489× | 0 / 0 / 24 | 0.351× | 0.577× |
| 2 | call µs | 640 × 480 | loop | 10,705.316 | 96.880 | 110.501× | 24 / 0 / 0 | 29.842× | 460.932× |
| 2 | call µs | 640 × 480 | columns | 898.995 | 96.880 | 9.279× | 24 / 0 / 0 | 6.408× | 14.895× |
| 2 | call µs | 100,000 × 120,000 | columns | 205,303.028 | 203.691 | 1007.914× | 24 / 0 / 0 | 731.236× | 1662.564× |
| 2 | empty ms | 3 × 4 | loop | 109.012 | 112.341 | 0.970× | 12 / 0 / 12 | 0.688× | 1.158× |
| 2 | empty ms | 3 × 4 | columns | 108.896 | 112.341 | 0.969× | 7 / 0 / 17 | 0.876× | 1.123× |
| 2 | empty ms | 640 × 480 | loop | 117.197 | 112.034 | 1.046× | 17 / 0 / 7 | 0.909× | 1.351× |
| 2 | empty ms | 640 × 480 | columns | 108.415 | 112.034 | 0.968× | 5 / 0 / 19 | 0.844× | 1.087× |
| 2 | empty ms | 100,000 × 120,000 | columns | 339.962 | 118.203 | 2.876× | 24 / 0 / 0 | 1.959× | 3.733× |
| 2 | prepared ms | 3 × 4 | loop | 47.733 | 49.174 | 0.971× | 9 / 0 / 15 | 0.865× | 1.182× |
| 2 | prepared ms | 3 × 4 | columns | 48.003 | 49.174 | 0.976× | 10 / 0 / 14 | 0.810× | 1.124× |
| 2 | prepared ms | 640 × 480 | loop | 64.102 | 55.768 | 1.149× | 20 / 0 / 4 | 0.918× | 1.934× |
| 2 | prepared ms | 640 × 480 | columns | 52.347 | 55.768 | 0.939× | 6 / 0 / 18 | 0.721× | 1.097× |
| 2 | prepared ms | 100,000 × 120,000 | columns | 292.123 | 60.208 | 4.852× | 24 / 0 / 0 | 3.539× | 6.645× |

## Timing boundaries

The 2,688 in-memory calls include all of the public function's checks. The 2,304 launches include starting an interpreter, importing the required code, reading the same JSON, decoding it and printing the exact answer through process exit. The grid function converts the lists into tuples before checking every input. Both controls operate on lists and perform no extra validation. All answers matched a separate calculation based on rational crossings and fourth-degree interpolation.

The loop tests each point in a rectangle. The column control uses the active constraints to sum all valid points in a column with arithmetic. At 100,000 × 120,000 only that stronger control was timed. The [arithmetic study](../RESULTS.md) covers dedicated shortcuts for each application.

Bytecode writes were disabled during the measurements. The empty setting started with an empty bytecode directory. The prepared setting created bytecode before timing. Neither clears the file cache of the operating system. Installation and generating the input are outside both clocks.

## Reproduce the comparison

Run from this directory. Verification uses the stored times. Send new measurements to fresh paths.

~~~sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb time_call.py --turn 1 --dest "$work/one.jsonl"
python3.15 -IBS -bb time_call.py --turn 2 --dest "$work/two.jsonl"
~~~
