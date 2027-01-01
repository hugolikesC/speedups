# Four kinds of sums through one entry point

[Protocol](PLAN.md) · [Reader selection](../RESULTS.md) · [Timing code](time_call.py) · [Measurements](measurements)

The middle mix contains 18 one-dimensional sums of 200,000 terms and six grids of 640 × 480. With the interpreter running, the ordinary loops took 390.3× and 432.7× as long as the public formula function. Using the original syntax-tree reader with the same arithmetic took 1.893× and 1.998× as long. The public method itself took 4.39× and 4.13× as long as arithmetic that already had the complete request.

## Launch through exit

A ratio above one favors the public function. A recommendation requires at least 1.10× across the whole mix in each of four launch settings. Individual jobs can still lose.

| Size | Control | Empty first | Empty second | Prepared first | Prepared second | Meets rule |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| small | loop | 0.919× | 0.939× | 0.974× | 0.998× | No |
| small | reference | 1.142× | 1.039× | 1.099× | 1.060× | No |
| medium | loop | 1.240× | 1.261× | 1.698× | 1.716× | Yes |
| medium | reference | 1.118× | 1.015× | 1.075× | 1.039× | No |
| large | loop | 2.697× | 2.586× | 4.703× | 4.786× | Yes |
| large | reference | 1.152× | 1.028× | 1.114× | 1.035× | No |

## The inputs

The small mix uses eight terms or a 3 × 4 grid. The middle mix uses 200,000 terms or a 640 × 480 grid. The large mix uses a million terms or a 1,600 × 1,200 grid. Every mix includes six applications per calculation. The [additional applications](../transfer) include both the integer parameters and ordinary loops. The reference reads the formula through Python's syntax tree. The ready control receives coefficients and a selected route without reading or validation. This last control is measured in memory only.

The 4,032 timed calls include the public function's input checks and any fallback. The 2,592 separate interpreter launches include imports, reading identical JSON, decoding, printing one integer and capturing the output. The ordinary loop ignores the formula and uses the parameters directly. All answers matched independent arithmetic. The [additional tests](check.py) cover both valid and rejected expressions.

Pass one used CPython 3.13.18 on an Apple Silicon Mac. Pass two used 3.15.3 on the same machine, reversing job and method orders. Installation, preparing bytecode, generating inputs and checking outputs are outside the clocks. Bytecode writes were disabled. System files could remain cached.

## Mix totals

The times are means of 24 per-job medians over seven blocks for calls and three for launches. Wins and losses refer to the public function. Low and high are individual ratios.

| Pass | Boundary | Size | Control | Control time | Public time | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | call µs | small | loop | 2.325 | 65.654 | 0.035× | 0 / 0 / 24 | 0.019× | 0.063× |
| 1 | call µs | small | reference | 131.483 | 65.654 | 2.003× | 24 / 0 / 0 | 1.673× | 2.365× |
| 1 | call µs | small | ready | 7.290 | 65.654 | 0.111× | 0 / 0 / 24 | 0.039× | 0.235× |
| 1 | call µs | medium | loop | 40,269.826 | 103.167 | 390.337× | 24 / 0 / 0 | 48.815× | 952.962× |
| 1 | call µs | medium | reference | 195.312 | 103.167 | 1.893× | 24 / 0 / 0 | 1.463× | 2.564× |
| 1 | call µs | medium | ready | 23.481 | 103.167 | 0.228× | 0 / 0 / 24 | 0.066× | 0.634× |
| 1 | call µs | large | loop | 207,212.325 | 113.910 | 1819.092× | 24 / 0 / 0 | 352.516× | 3349.209× |
| 1 | call µs | large | reference | 211.300 | 113.910 | 1.855× | 24 / 0 / 0 | 1.399× | 2.403× |
| 1 | call µs | large | ready | 30.535 | 113.910 | 0.268× | 0 / 0 / 24 | 0.071× | 0.491× |
| 1 | empty ms | small | loop | 103.003 | 112.090 | 0.919× | 3 / 0 / 21 | 0.779× | 1.130× |
| 1 | empty ms | small | reference | 127.979 | 112.090 | 1.142× | 24 / 0 / 0 | 1.042× | 1.263× |
| 1 | empty ms | medium | loop | 140.749 | 113.519 | 1.240× | 22 / 0 / 2 | 0.861× | 1.464× |
| 1 | empty ms | medium | reference | 126.887 | 113.519 | 1.118× | 22 / 0 / 2 | 0.845× | 1.310× |
| 1 | empty ms | large | loop | 304.008 | 112.716 | 2.697× | 24 / 0 / 0 | 1.373× | 4.196× |
| 1 | empty ms | large | reference | 129.813 | 112.716 | 1.152× | 23 / 0 / 1 | 0.950× | 1.290× |
| 1 | prepared ms | small | loop | 55.615 | 57.075 | 0.974× | 8 / 0 / 16 | 0.864× | 1.137× |
| 1 | prepared ms | small | reference | 62.740 | 57.075 | 1.099× | 23 / 0 / 1 | 0.983× | 1.310× |
| 1 | prepared ms | medium | loop | 114.650 | 67.540 | 1.698× | 24 / 0 / 0 | 1.154× | 2.370× |
| 1 | prepared ms | medium | reference | 72.622 | 67.540 | 1.075× | 22 / 0 / 2 | 0.891× | 1.227× |
| 1 | prepared ms | large | loop | 295.890 | 62.909 | 4.703× | 24 / 0 / 0 | 1.971× | 6.700× |
| 1 | prepared ms | large | reference | 70.090 | 62.909 | 1.114× | 18 / 0 / 6 | 0.857× | 1.480× |
| 2 | call µs | small | loop | 2.847 | 83.300 | 0.034× | 0 / 0 / 24 | 0.016× | 0.067× |
| 2 | call µs | small | reference | 168.477 | 83.300 | 2.023× | 24 / 0 / 0 | 1.745× | 2.327× |
| 2 | call µs | small | ready | 8.438 | 83.300 | 0.101× | 0 / 0 / 24 | 0.036× | 0.221× |
| 2 | call µs | medium | loop | 45,961.946 | 106.219 | 432.710× | 24 / 0 / 0 | 36.264× | 973.117× |
| 2 | call µs | medium | reference | 212.207 | 106.219 | 1.998× | 24 / 0 / 0 | 1.555× | 2.422× |
| 2 | call µs | medium | ready | 25.694 | 106.219 | 0.242× | 0 / 0 / 24 | 0.052× | 0.614× |
| 2 | call µs | large | loop | 257,717.700 | 148.854 | 1731.344× | 24 / 0 / 0 | 272.845× | 3227.003× |
| 2 | call µs | large | reference | 266.243 | 148.854 | 1.789× | 24 / 0 / 0 | 1.303× | 2.653× |
| 2 | call µs | large | ready | 29.554 | 148.854 | 0.199× | 0 / 0 / 24 | 0.061× | 0.394× |
| 2 | empty ms | small | loop | 127.464 | 135.710 | 0.939× | 4 / 0 / 20 | 0.758× | 1.111× |
| 2 | empty ms | small | reference | 141.060 | 135.710 | 1.039× | 19 / 0 / 5 | 0.932× | 1.146× |
| 2 | empty ms | medium | loop | 165.208 | 131.034 | 1.261× | 20 / 0 / 4 | 0.947× | 1.644× |
| 2 | empty ms | medium | reference | 133.036 | 131.034 | 1.015× | 14 / 0 / 10 | 0.883× | 1.124× |
| 2 | empty ms | large | loop | 314.396 | 121.571 | 2.586× | 24 / 0 / 0 | 1.281× | 4.545× |
| 2 | empty ms | large | reference | 124.949 | 121.571 | 1.028× | 15 / 0 / 9 | 0.802× | 1.254× |
| 2 | prepared ms | small | loop | 52.784 | 52.868 | 0.998× | 8 / 0 / 16 | 0.881× | 1.258× |
| 2 | prepared ms | small | reference | 56.026 | 52.868 | 1.060× | 19 / 0 / 5 | 0.958× | 1.196× |
| 2 | prepared ms | medium | loop | 97.074 | 56.583 | 1.716× | 23 / 0 / 1 | 0.945× | 2.617× |
| 2 | prepared ms | medium | reference | 58.773 | 56.583 | 1.039× | 17 / 0 / 7 | 0.900× | 1.195× |
| 2 | prepared ms | large | loop | 273.205 | 57.085 | 4.786× | 24 / 0 / 0 | 1.665× | 7.048× |
| 2 | prepared ms | large | reference | 59.082 | 57.085 | 1.035× | 16 / 0 / 8 | 0.854× | 1.252× |

## By calculation

Within each six-application group, each cell compares the control's total with the time for the public function. The two numbers give pass one and pass two. Use these small groups to interpret the mix, with caution about close results.

| Size | Control | Boundary | Rates | Rounded | Paired | Grid |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| small | loop | call | 0.030× / 0.031× | 0.043× / 0.042× | 0.048× / 0.049× | 0.027× / 0.023× |
| small | loop | empty | 0.916× / 0.944× | 0.973× / 0.991× | 0.929× / 0.876× | 0.870× / 0.955× |
| small | loop | prepared | 0.965× / 0.956× | 0.946× / 0.997× | 0.988× / 0.951× | 0.994× / 1.084× |
| small | reference | call | 1.929× / 2.057× | 2.097× / 2.129× | 1.911× / 1.921× | 2.090× / 2.025× |
| small | reference | empty | 1.140× / 1.045× | 1.135× / 1.042× | 1.185× / 1.029× | 1.113× / 1.043× |
| small | reference | prepared | 1.116× / 1.058× | 1.084× / 1.060× | 1.117× / 1.046× | 1.076× / 1.075× |
| small | ready | call | 0.148× / 0.138× | 0.067× / 0.057× | 0.180× / 0.168× | 0.049× / 0.045× |
| medium | loop | call | 436.867× / 561.183× | 599.716× / 552.394× | 534.845× / 541.299× | 141.377× / 90.719× |
| medium | loop | empty | 1.302× / 1.383× | 1.266× / 1.290× | 1.329× / 1.370× | 1.072× / 0.983× |
| medium | loop | prepared | 1.735× / 1.831× | 1.712× / 1.750× | 1.961× / 2.056× | 1.357× / 1.133× |
| medium | reference | call | 1.927× / 2.137× | 1.991× / 1.799× | 1.849× / 2.052× | 1.856× / 1.930× |
| medium | reference | empty | 1.137× / 1.034× | 1.135× / 1.010× | 1.118× / 1.023× | 1.082× / 0.993× |
| medium | reference | prepared | 1.069× / 1.027× | 1.079× / 1.040× | 1.087× / 1.076× | 1.065× / 1.003× |
| medium | ready | call | 0.145× / 0.234× | 0.113× / 0.108× | 0.344× / 0.324× | 0.255× / 0.231× |
| large | loop | call | 1,914.211× / 2,361.970× | 2,804.979× / 2,608.829× | 2,461.513× / 2,151.143× | 836.031× / 572.034× |
| large | loop | empty | 2.572× / 3.050× | 2.825× / 2.570× | 3.200× / 3.170× | 2.179× / 1.589× |
| large | loop | prepared | 5.020× / 5.474× | 4.565× / 4.825× | 5.569× / 6.185× | 3.662× / 2.543× |
| large | reference | call | 1.915× / 1.986× | 2.024× / 1.968× | 1.751× / 1.573× | 1.813× / 1.712× |
| large | reference | empty | 1.144× / 1.066× | 1.164× / 0.973× | 1.136× / 0.997× | 1.163× / 1.077× |
| large | reference | prepared | 1.139× / 1.034× | 1.126× / 1.085× | 0.999× / 1.024× | 1.195× / 1.003× |
| large | ready | call | 0.229× / 0.169× | 0.153× / 0.172× | 0.334× / 0.236× | 0.298× / 0.206× |

## Reproduction

Run from this folder. Use a separate destination for each new pass.

~~~sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb time_call.py --turn 1 --dest "$work/one.jsonl"
python3.15 -IBS -bb time_call.py --turn 2 --dest "$work/two.jsonl"
~~~
