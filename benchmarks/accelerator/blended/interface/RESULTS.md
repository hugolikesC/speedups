# The first checked total for a tiered charge

[Protocol](PLAN.md) · [Stored measurements](measurements) · [Timing code](time_call.py) · [Method comparison](../RESULTS.md)

Across 24 applications at 200,000 positions, an ordinary loop took 764.8× and 839.9× as long as the checked function in memory. From launch with an empty bytecode directory the ratios were 1.273× and 1.233×. With prepared bytecode they were 1.624× and 1.516×. At one million positions the launch ratios reached 2.574× and 2.367× with empty bytecode and 3.775× and 3.488× with prepared bytecode.

Both longer lengths met the rule for a launch recommendation on this mix. Individual jobs can still lose. At eight positions the ordinary loop won all 24 in-memory comparisons in each pass. A specialized shortcut is a stronger control than a loop. The [earlier study](../RESULTS.md) shows that the application specialists still had an advantage in the calculation itself.

## Details

The same Apple Silicon Mac ran CPython 3.13.18 and then 3.15.3. The second pass reversed both job and method order. Each row shows means of 24 medians. Calls use seven pairs, launches three. Ratios above one favor the checked public method. Low and high give individual ratios. Each method received the same input values, with no prior answers or saved plans.

| Pass | Boundary | Positions | Loop | Tiered | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | call µs | 8 | 1.345 | 10.689 | 0.126× | 0 / 0 / 24 | 0.080× | 0.216× |
| 1 | call µs | 200,000 | 30,646.592 | 40.070 | 764.834× | 24 / 0 / 0 | 439.870× | 1,607.486× |
| 1 | call µs | 1,000,000 | 156,128.547 | 59.234 | 2,635.776× | 24 / 0 / 0 | 1,318.787× | 4,409.400× |
| 1 | empty ms | 8 | 83.663 | 87.125 | 0.960× | 5 / 0 / 19 | 0.844× | 1.198× |
| 1 | empty ms | 200,000 | 117.305 | 92.177 | 1.273× | 23 / 0 / 1 | 0.986× | 1.657× |
| 1 | empty ms | 1,000,000 | 239.716 | 93.145 | 2.574× | 24 / 0 / 0 | 1.885× | 3.498× |
| 1 | prepared ms | 8 | 41.646 | 42.842 | 0.972× | 9 / 0 / 15 | 0.588× | 1.260× |
| 1 | prepared ms | 200,000 | 74.416 | 45.820 | 1.624× | 24 / 0 / 0 | 1.402× | 2.202× |
| 1 | prepared ms | 1,000,000 | 200.114 | 53.004 | 3.775× | 24 / 0 / 0 | 2.555× | 5.225× |
| 2 | call µs | 8 | 1.075 | 8.575 | 0.125× | 0 / 0 / 24 | 0.079× | 0.214× |
| 2 | call µs | 200,000 | 25,538.181 | 30.404 | 839.947× | 24 / 0 / 0 | 424.188× | 1,637.142× |
| 2 | call µs | 1,000,000 | 129,796.089 | 46.469 | 2,793.193× | 24 / 0 / 0 | 1,349.829× | 6,146.038× |
| 2 | empty ms | 8 | 89.894 | 91.592 | 0.981× | 5 / 0 / 19 | 0.801× | 1.827× |
| 2 | empty ms | 200,000 | 112.204 | 90.974 | 1.233× | 23 / 0 / 1 | 0.990× | 1.600× |
| 2 | empty ms | 1,000,000 | 221.776 | 93.682 | 2.367× | 24 / 0 / 0 | 1.638× | 3.293× |
| 2 | prepared ms | 8 | 39.036 | 40.002 | 0.976× | 8 / 0 / 16 | 0.794× | 1.138× |
| 2 | prepared ms | 200,000 | 67.844 | 44.759 | 1.516× | 24 / 0 / 0 | 1.137× | 2.217× |
| 2 | prepared ms | 1,000,000 | 172.767 | 49.532 | 3.488× | 24 / 0 / 0 | 2.126× | 6.339× |

## What was included

The 2,016 timed calls included all public input checks. The 1,728 timed processes read JSON from standard input. The clock included launch, imports, reading, decoding, the complete calculation, formatting, output capture and exit. All answers matched an independent reference. The typed method converted the arrays to tuples and checked the entire expression. The control included only the application loop and the helpers it actually used. Its tuple tests were changed to list tests for decoded arrays so it could use the input directly. It performed no additional validation.

Both launch settings disable writes. One starts with an empty bytecode directory. The other starts with bytecode prepared before the clock. Neither clears the system file cache. Installation and input generation are excluded. Only three pairs per launch job were recorded. A small difference should be treated cautiously.

## Reproduction

From this folder, verify the public method on the full set of 3,072 examples and reconstruct the published table. Use separate paths for new measurements.

```sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb time_call.py --turn 1 --dest "$work/one.jsonl"
python3.15 -IBS -bb time_call.py --turn 2 --dest "$work/two.jsonl"
```
