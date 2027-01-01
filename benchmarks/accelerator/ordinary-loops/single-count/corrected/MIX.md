# How often does the larger request need to occur?

On the 384 cases with imports ready, the first whole percentage of larger requests at which the wrapper beat direct Python in every pass fell from **36% with 0.43 to 29% with 0.44**. At 30%, the two Python 3.15 passes switch from favouring direct Python to favouring the wrapper. The two Python 3.13 passes already favoured 0.43.

This is a calculation from the [corrected observations](measurements), added after the [original comparison](../RESULTS.md). It describes this mix on one Apple Silicon Mac. It estimates neither a universal cutoff nor the time for an intermediate input size.

[Download the interactive chart](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.3.0/First-answer-mix.html) · [Chart source](mix.html) · [Reproduce the calculation](mix.py) · [Timing tables](TABLES.md) · [Launch selection](SUBSET.md)

## With imports ready

Each request has nominal size 8 or 4,096. Give every case equal weight within each size. Each column shows the lowest and highest ratio across four passes. A ratio above one means the wrapper used less total time. No new timings were taken.

| Requests at 4,096 | Direct / 0.43 | Direct / 0.44 |
| ---: | ---: | ---: |
| 0% | 0.0073–0.0090× | 0.0103–0.0134× |
| 10% | 0.3760–0.5348× | 0.4843–0.7098× |
| 20% | 0.6640–0.9250× | 0.8059–1.1421× |
| 28% | 0.8527–1.1715× | 0.9973–1.3854× |
| 29% | 0.8741–1.1992× | 1.0182–1.4113× |
| 30% | 0.8952–1.2262× | 1.0385–1.4365× |
| 33% | 0.9559–1.3035× | 1.0962–1.5073× |
| 34% | 0.9754–1.3282× | 1.1144–1.5295× |
| 35% | 0.9945–1.3523× | 1.1321–1.5511× |
| 36% | 1.0132–1.3760× | 1.1494–1.5720× |
| 50% | 1.2434–1.6605× | 1.3522–1.8118× |
| 100% | 1.7584–2.2642× | 1.7505–2.2551× |

At size eight, direct Python won every individual comparison. At 4,096 the 0.44 wrapper won 162 to 214 of 384 cases per pass. Only **145 of 384** beat direct Python in all four passes at that size. A few expensive computations can outweigh many losses. The larger jobs used the arithmetic shortcuts already present in 0.43.

## The same 31 programs at three boundaries

To separate the effect of launching Python from the choice of programs, keep exactly the [31 programs selected earlier](SUBSET.md), including their original arguments. The first row uses only their records from the 384-case panel. Each interval spans all four passes.

| Boundary | Direct / 0.44 at 8 | Direct / 0.44 at 4,096 | Individual wins at 4,096 |
| --- | ---: | ---: | ---: |
| Ready | 0.0100–0.0158× | 0.9456–1.1588× | 12–23 of 31 |
| Empty bytecode | 0.9024–0.9250× | 0.8554–0.8732× | 0 of 31 |
| Prepared bytecode | 0.9369–0.9619× | 0.9183–0.9294× | 1–3 of 31 |

With imports ready, the larger requests favoured the wrapper on 3.13 and direct Python on 3.15. From launch through exit, direct Python had the lower total time at both sizes in every pass, so every mixture also favours direct Python. Individual wins still occurred. The 31 programs were selected to study planning costs. These launches do not measure the other 353 cases.

## How sensitive is the result to the examples?

Remove one of the 16 groups at a time. Across the 16 resulting sets of 360 cases, the first whole share at which 0.44 won every pass varied from **26% to 32%**. Requiring a direct-to-wrapper time ratio above 1.10 moved the range to **31% to 39%**. These are sensitivity checks on the same records, not independent replications.

Each cell gives the first whole percentage at which every pass clears the stated ratio. A dash means at least one pass never cleared it. The first four rows aggregate different sets of cases. The final column removes only the named group from the full set.

| Group with imports ready | Cases | 0.43 > 1 | 0.43 > 1.10 | 0.44 > 1 | 0.44 > 1.10 | 0.44 > 1 with group removed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All cases | 384 | 36% | 41% | 29% | 34% | n/a |
| Development | 192 | 43% | 55% | 29% | 41% | n/a |
| Additional | 120 | 26% | 30% | 19% | 22% | n/a |
| Other shapes | 72 | 69% | 79% | 69% | 81% | n/a |
| [Expressions](../../expressions/applications) | 24 | 33% | 37% | 27% | 31% | 29% |
| [Remainders](../../remainders/applications) | 24 | — | — | — | — | 28% |
| [Routes](../../routes/applications) | 24 | 36% | 43% | 12% | 15% | 29% |
| [Transfer](../../routes/transfer) | 24 | 35% | 42% | 12% | 16% | 29% |
| [Combined](../../combinations/applications) | 24 | 47% | 60% | 41% | 54% | 28% |
| [Field](../../field/applications) | 24 | 58% | — | 53% | — | 28% |
| [More combinations](../../combinations/fresh) | 24 | 83% | — | 54% | — | 29% |
| [Varied](../../plain-sums/transfer/applications) | 24 | — | — | — | — | 28% |
| [Original](../../applications) | 24 | 27% | 30% | 17% | 19% | 31% |
| [Older transfer](../../transfer) | 24 | 22% | 25% | 12% | 14% | 32% |
| [Further](../../further) | 24 | 20% | 23% | 16% | 17% | 32% |
| [Broader](../../broader/applications) | 24 | — | — | — | — | 29% |
| [Powers](../../power-sums/applications) | 24 | 57% | 66% | 57% | 66% | 27% |
| [Relative](../../range-lengths/applications) | 24 | 78% | 94% | 80% | 96% | 27% |
| [Near](../../plain-sums/applications) | 24 | — | — | — | — | 27% |
| [Distant](../../plain-sums/applications) | 24 | 59% | 66% | 60% | 66% | 26% |

## Arithmetic and scope

For each method and pass, take the median for each case at each size, then sum across cases. Call the two sums S and L. For p percent large requests the weighted time is `((100 − p) × S + p × L) / 100`. Divide the weighted direct time by the weighted wrapper time. For a strict comparison with 1.10, use `10 × direct > 11 × wrapper`. Equality does not qualify. The script solves the inequality and checks every integer share from zero to 100.

The same probability of a large request applies to every case. This assumes independent first answers with the original timing boundaries and no reuse between jobs. An actual stream can change the frequency of functions, the benefit of caching and the costs of startup. Sizes describe generator inputs. Some functions visit many more points than others.

The corrected study contains four passes over two argument seeds on CPython 3.13 and 3.15. There are nine observations per method and case with imports ready and three per launch condition. The earlier implementation with the fallback bug contributes no timings.

From the source tree use `python3.13 -IBS -bb benchmarks/accelerator/ordinary-loops/single-count/corrected/mix.py verify`. The full [study replay](../RESULTS.md#reproduction) checks the answers and the original source inventory.
