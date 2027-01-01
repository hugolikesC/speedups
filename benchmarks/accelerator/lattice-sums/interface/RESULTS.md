# The first checked total for a charge selected by two schedules

[Protocol](PLAN.md) · [Stored measurements](measurements) · [Timing code](time_call.py) · [Method comparison](../RESULTS.md)

Across 24 applications with different rates at 200,000 positions, an ordinary loop took 849.4× and 758.3× as long as the checked function in memory. From launch with an empty bytecode directory the ratios were 1.272× and 1.340×. With prepared bytecode they were 1.651× and 1.691×. At one million positions the launch ratios reached 2.928× and 3.076× with empty bytecode and 4.160× and 4.870× with prepared bytecode.

Both longer lengths met the rule for a launch recommendation on this mix. Individual jobs can still lose. At eight positions the ordinary loop won all 24 in-memory comparisons in each pass. A specialized shortcut is a stronger control than a loop. The [earlier study](../RESULTS.md) shows that the application specialists still had an advantage in the calculation itself.

## Details

The same Apple Silicon Mac ran CPython 3.13.18 and then 3.15.3. The second pass reversed both job and method order. Each row shows means of 24 medians. Calls use seven pairs, launches three. Ratios above one favor the checked public method. Low and high give individual ratios. Each method received the same input values, with no prior answers or saved plans.

| Pass | Boundary | Positions | Loop | Paired | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | call µs | 8 | 1.151 | 6.429 | 0.179× | 0 / 0 / 24 | 0.098× | 0.359× |
| 1 | call µs | 200,000 | 32,988.773 | 38.838 | 849.384× | 24 / 0 / 0 | 423.950× | 2,260.251× |
| 1 | call µs | 1,000,000 | 175,686.436 | 67.219 | 2,613.652× | 24 / 0 / 0 | 1,321.014× | 5,180.904× |
| 1 | empty ms | 8 | 87.786 | 91.258 | 0.962× | 8 / 0 / 16 | 0.805× | 1.079× |
| 1 | empty ms | 200,000 | 122.466 | 96.268 | 1.272× | 24 / 0 / 0 | 1.118× | 1.550× |
| 1 | empty ms | 1,000,000 | 272.072 | 92.935 | 2.928× | 24 / 0 / 0 | 2.058× | 3.924× |
| 1 | prepared ms | 8 | 41.407 | 42.024 | 0.985× | 8 / 0 / 16 | 0.882× | 1.160× |
| 1 | prepared ms | 200,000 | 77.590 | 47.001 | 1.651× | 24 / 0 / 0 | 1.218× | 2.024× |
| 1 | prepared ms | 1,000,000 | 232.968 | 56.007 | 4.160× | 24 / 0 / 0 | 3.011× | 5.570× |
| 2 | call µs | 8 | 1.095 | 6.043 | 0.181× | 0 / 0 / 24 | 0.101× | 0.367× |
| 2 | call µs | 200,000 | 38,231.844 | 50.415 | 758.345× | 24 / 0 / 0 | 327.863× | 2,321.486× |
| 2 | call µs | 1,000,000 | 205,694.531 | 83.050 | 2,476.744× | 24 / 0 / 0 | 1,387.481× | 4,790.813× |
| 2 | empty ms | 8 | 86.850 | 91.036 | 0.954× | 4 / 0 / 20 | 0.810× | 1.165× |
| 2 | empty ms | 200,000 | 123.998 | 92.562 | 1.340× | 24 / 0 / 0 | 1.128× | 1.594× |
| 2 | empty ms | 1,000,000 | 294.709 | 95.821 | 3.076× | 24 / 0 / 0 | 2.374× | 3.924× |
| 2 | prepared ms | 8 | 39.541 | 41.924 | 0.943× | 6 / 0 / 18 | 0.746× | 1.085× |
| 2 | prepared ms | 200,000 | 78.846 | 46.618 | 1.691× | 24 / 0 / 0 | 1.273× | 2.486× |
| 2 | prepared ms | 1,000,000 | 241.529 | 49.594 | 4.870× | 24 / 0 / 0 | 2.839× | 7.525× |

## What was included

The 2,016 timed calls included all public input checks. The 1,728 timed processes read JSON from standard input. The clock included launch, imports, reading, decoding, the complete calculation, formatting, output capture and exit. All answers matched an independent reference. The typed method converted the arrays to tuples, then checked both lines, the comparison, length and weights. The control included only the application loop and the helpers it used. It could use the decoded arrays directly, with no additional validation.

Both launch settings disable writes. One starts with an empty bytecode directory. The other starts with bytecode prepared before the clock. Neither clears the system file cache. Installation and input generation are excluded. Only three pairs per launch job were recorded. A small difference should be treated cautiously.

## Reproduction

From this folder, verify the public method on the full set of 14,148 examples and reconstruct the published table. Use separate paths for new measurements.

```sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb time_call.py --turn 1 --dest "$work/one.jsonl"
python3.15 -IBS -bb time_call.py --turn 2 --dest "$work/two.jsonl"
```
