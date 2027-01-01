# Faster input and exact arithmetic in Curve

[Plan](PLAN.md) · [Method](README.md) · [Recordings](measurements) · [Rebuild this table](audit.py)

The combined method met all planned timing thresholds. On 72 transfer problems the original took 5.464× and 5.312× as long from in-memory JSON. Across 96 single commands the ratios were 0.999× and 1.024×. Launching the original once per request took 26.259× and 30.672× as long as one new batch of 32. A single Python process handling the same batch took 4.340× and 4.763× as long.

Time columns are the mean of individual job medians, except for the two consecutive executions of each new copy. Ratios divide the sum of baseline times by the sum of candidate times. Values above one, wins and losses all refer to the candidate. Both passes ran on one Apple Silicon Mac. Pass two reversed the job and method orders.

## One call from a JSON slice

Arithmetic replaces only the calculation. Reader replaces only decoding, validation and collecting decision boundaries. Both replaces both parts. The baseline is the 1.0.0 decoder and calculation. Each call starts from the same in-memory data and returns an exact integer. The clock excludes file I/O, process startup, formatting and checking the result.

| Pass | Set | Positions | Candidate | Jobs | Original µs | Candidate µs | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | initial | All | Arithmetic | 72 | 14.874 | 11.538 | 1.289× | 69 | 0 | 3 | 0.960× | 1.785× |
| 1 | initial | All | Reader | 72 | 14.874 | 5.778 | 2.574× | 72 | 0 | 0 | 1.568× | 5.032× |
| 1 | initial | All | Both | 72 | 14.874 | 2.726 | 5.457× | 72 | 0 | 0 | 1.886× | 14.744× |
| 1 | transfer | All | Arithmetic | 72 | 18.714 | 14.934 | 1.253× | 66 | 0 | 6 | 0.742× | 1.752× |
| 1 | transfer | All | Reader | 72 | 18.714 | 7.006 | 2.671× | 72 | 0 | 0 | 1.605× | 4.922× |
| 1 | transfer | All | Both | 72 | 18.714 | 3.425 | 5.464× | 72 | 0 | 0 | 1.932× | 15.525× |
| 1 | transfer | 8 | Arithmetic | 24 | 16.010 | 12.505 | 1.280× | 24 | 0 | 0 | 1.142× | 1.498× |
| 1 | transfer | 8 | Reader | 24 | 16.010 | 5.037 | 3.179× | 24 | 0 | 0 | 2.594× | 4.383× |
| 1 | transfer | 8 | Both | 24 | 16.010 | 1.625 | 9.853× | 24 | 0 | 0 | 6.201× | 13.655× |
| 1 | transfer | 200000 | Arithmetic | 24 | 17.606 | 12.785 | 1.377× | 23 | 0 | 1 | 0.967× | 1.752× |
| 1 | transfer | 200000 | Reader | 24 | 17.606 | 5.882 | 2.993× | 24 | 0 | 0 | 1.962× | 4.922× |
| 1 | transfer | 200000 | Both | 24 | 17.606 | 2.028 | 8.682× | 24 | 0 | 0 | 2.866× | 15.525× |
| 1 | transfer | 1000000000000000 | Arithmetic | 24 | 22.526 | 19.512 | 1.154× | 19 | 0 | 5 | 0.742× | 1.704× |
| 1 | transfer | 1000000000000000 | Reader | 24 | 22.526 | 10.101 | 2.230× | 24 | 0 | 0 | 1.605× | 4.339× |
| 1 | transfer | 1000000000000000 | Both | 24 | 22.526 | 6.622 | 3.402× | 24 | 0 | 0 | 1.932× | 10.071× |
| 1 | boundary | All | Arithmetic | 96 | 46.206 | 32.265 | 1.432× | 76 | 0 | 20 | 0.814× | 4.030× |
| 1 | boundary | All | Reader | 96 | 46.206 | 27.549 | 1.677× | 95 | 0 | 1 | 0.970× | 6.594× |
| 1 | boundary | All | Both | 96 | 46.206 | 14.272 | 3.238× | 96 | 0 | 0 | 1.204× | 43.911× |
| 2 | initial | All | Arithmetic | 72 | 15.011 | 11.772 | 1.275× | 70 | 0 | 2 | 0.961× | 1.667× |
| 2 | initial | All | Reader | 72 | 15.011 | 5.924 | 2.534× | 72 | 0 | 0 | 1.572× | 4.614× |
| 2 | initial | All | Both | 72 | 15.011 | 2.703 | 5.553× | 72 | 0 | 0 | 1.980× | 14.995× |
| 2 | transfer | All | Arithmetic | 72 | 18.083 | 14.414 | 1.255× | 67 | 0 | 5 | 0.796× | 1.831× |
| 2 | transfer | All | Reader | 72 | 18.083 | 6.866 | 2.634× | 72 | 0 | 0 | 1.357× | 5.768× |
| 2 | transfer | All | Both | 72 | 18.083 | 3.404 | 5.312× | 72 | 0 | 0 | 2.069× | 17.026× |
| 2 | transfer | 8 | Arithmetic | 24 | 13.776 | 10.894 | 1.265× | 24 | 0 | 0 | 1.125× | 1.386× |
| 2 | transfer | 8 | Reader | 24 | 13.776 | 4.158 | 3.313× | 24 | 0 | 0 | 2.462× | 4.777× |
| 2 | transfer | 8 | Both | 24 | 13.776 | 1.452 | 9.491× | 24 | 0 | 0 | 5.881× | 12.657× |
| 2 | transfer | 200000 | Arithmetic | 24 | 17.962 | 13.104 | 1.371× | 24 | 0 | 0 | 1.005× | 1.831× |
| 2 | transfer | 200000 | Reader | 24 | 17.962 | 6.076 | 2.956× | 24 | 0 | 0 | 2.293× | 5.768× |
| 2 | transfer | 200000 | Both | 24 | 17.962 | 1.896 | 9.475× | 24 | 0 | 0 | 3.008× | 17.026× |
| 2 | transfer | 1000000000000000 | Arithmetic | 24 | 22.512 | 19.245 | 1.170× | 19 | 0 | 5 | 0.796× | 1.490× |
| 2 | transfer | 1000000000000000 | Reader | 24 | 22.512 | 10.363 | 2.172× | 24 | 0 | 0 | 1.357× | 5.583× |
| 2 | transfer | 1000000000000000 | Both | 24 | 22.512 | 6.865 | 3.279× | 24 | 0 | 0 | 2.069× | 11.542× |
| 2 | boundary | All | Arithmetic | 96 | 45.536 | 31.096 | 1.464× | 76 | 0 | 20 | 0.781× | 4.422× |
| 2 | boundary | All | Reader | 96 | 45.536 | 29.093 | 1.565× | 95 | 0 | 1 | 0.896× | 6.448× |
| 2 | boundary | All | Both | 96 | 45.536 | 13.505 | 3.372× | 96 | 0 | 0 | 1.209× | 45.813× |

## Mean heap allocations per call

Go measured allocations separately with 12 calls per method and input after a warm-up call. These are allocation counts, independent of how many bytes each allocation requested.

| Set | Original | Arithmetic | Reader | Both |
| --- | ---: | ---: | ---: | ---: |
| initial | 423.3 | 279.3 | 196.4 | 61.2 |
| transfer | 516.1 | 352.5 | 233.0 | 89.3 |
| boundary | 1319.2 | 865.2 | 879.6 | 435.2 |

## One formula in a fresh process

Both programs read the same prepared file and print the total. The executable files had already run on this machine. Small differences in startup times can exceed the arithmetic saved.

| Pass | Set | Jobs | Original ms | New ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | All | 96 | 8.422 | 8.426 | 0.999× | 47 | 0 | 49 | 0.830× | 1.239× |
| 1 | Tiny | 24 | 8.513 | 8.558 | 0.995× | 10 | 0 | 14 | 0.841× | 1.204× |
| 1 | Long | 24 | 8.608 | 8.608 | 1.000× | 14 | 0 | 10 | 0.851× | 1.126× |
| 1 | New | 24 | 8.277 | 8.204 | 1.009× | 14 | 0 | 10 | 0.861× | 1.116× |
| 1 | Huge | 24 | 8.288 | 8.336 | 0.994× | 9 | 0 | 15 | 0.830× | 1.239× |
| 2 | All | 96 | 8.384 | 8.187 | 1.024× | 55 | 0 | 41 | 0.884× | 1.390× |
| 2 | Tiny | 24 | 8.148 | 8.054 | 1.012× | 13 | 0 | 11 | 0.912× | 1.168× |
| 2 | Long | 24 | 8.348 | 8.106 | 1.030× | 18 | 0 | 6 | 0.884× | 1.246× |
| 2 | New | 24 | 8.505 | 8.297 | 1.025× | 13 | 0 | 11 | 0.924× | 1.150× |
| 2 | Huge | 24 | 8.534 | 8.291 | 1.029× | 11 | 0 | 13 | 0.946× | 1.390× |

## First and second launch at a new path

For each of 24 applications, copy the executable into an unused temporary path and run it twice in order on the same prepared 200,000-position input. First and Again time only one invocation each. Total adds the measured local copy time to First. The operating system could already know the executable and retain file contents. The copy was local. No download, installation, cache clearing or changes to platform protection were part of this test.

| Pass | Observation | Jobs | Original ms | New ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | First | 24 | 73.852 | 61.782 | 1.195× | 13 | 0 | 11 | 0.512× | 5.375× |
| 1 | Again | 24 | 11.504 | 11.297 | 1.018× | 12 | 0 | 12 | 0.682× | 1.618× |
| 1 | Total | 24 | 76.224 | 64.727 | 1.178× | 13 | 0 | 11 | 0.517× | 5.206× |
| 2 | First | 24 | 65.111 | 63.461 | 1.026× | 15 | 0 | 9 | 0.813× | 1.296× |
| 2 | Again | 24 | 13.217 | 13.771 | 0.960× | 10 | 0 | 14 | 0.743× | 1.320× |
| 2 | Total | 24 | 67.289 | 65.636 | 1.025× | 13 | 0 | 11 | 0.827× | 1.286× |

## Several ready formulas

The candidate starts a single new process per batch. Separate launches 1.0.0 once for each distinct input. Python calls the checked 0.28.0 function on the entire batch in one interpreter. The two batch programs read the same JSON lines. Separate receives the individual files. No wait for incoming work is included.

| Pass | Requests | Baseline | Jobs | Baseline ms | Batch ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | Separate | 24 | 70.051 | 9.025 | 7.762× | 24 | 0 | 0 | 6.704× | 9.081× |
| 1 | 8 | Python | 24 | 45.755 | 9.025 | 5.070× | 24 | 0 | 0 | 4.295× | 6.047× |
| 1 | 32 | Separate | 24 | 282.819 | 10.770 | 26.259× | 24 | 0 | 0 | 7.624× | 40.816× |
| 1 | 32 | Python | 24 | 46.739 | 10.770 | 4.340× | 24 | 0 | 0 | 1.002× | 6.021× |
| 2 | 8 | Separate | 24 | 66.790 | 8.624 | 7.745× | 24 | 0 | 0 | 5.678× | 9.603× |
| 2 | 8 | Python | 24 | 39.844 | 8.624 | 4.620× | 24 | 0 | 0 | 3.668× | 5.154× |
| 2 | 32 | Separate | 24 | 265.732 | 8.664 | 30.672× | 24 | 0 | 0 | 23.087× | 36.420× |
| 2 | 32 | Python | 24 | 41.262 | 8.664 | 4.763× | 24 | 0 | 0 | 4.042× | 5.505× |

The timing runs checked 17,280 in-memory results and 19,392 printed answers across 8,448 child processes. The latter comprise 1,920 single launches, 192 launches of copies and 6,336 launches in the batch experiment. Python 3.13 and 3.15 controlled the passes. Inputs, installation, compilation and result checks were outside the timers. The command times include process startup, input, formatting, output capture and exit.
