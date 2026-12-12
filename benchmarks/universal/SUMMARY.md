# Choosing when to share work on unfamiliar batches

One policy beat direct evaluation on eight of nine held-back batches in two runs. Six wins in each run exceeded a speed ratio of 1.10. It also saved time over the strongest single fixed strategy for the entire mix. Yet we could beat the policy by choosing a different fixed strategy for each batch with hindsight. The [complete tables](RESULTS.md) show the cost of those choices.

## How the choice was made

Eight contributors each designed a batch processor. We also entered the earlier automatic selector. All nine had to produce the same ordered answers as direct evaluation and report exactly how many calls they made. Each passed 247 checks, including 73 batches with exceptions. We tested four fixed methods on the same inputs. They evaluated every item directly, grouped by key, used a cache, or built a dictionary during one pass.

Each batch starts empty. Functions must be pure. Equal keys must guarantee interchangeable results, and callers must be able to share each result safely. These conditions exclude writing to a database or creating mutable objects that must be independent.

The [protocol](README.md) used 18 selection workloads. Each case contributes equally to the geometric mean of the fastest fixed time divided by the automatic time. A ratio above one favors the automatic method. We [recorded the choice](selected.json) before opening another nine batches.

[Method E](E/README.md) won selection. Its initial calls do useful work. Their cost helps determine whether to try a dictionary. An apparently expensive lookup can send the remaining items to direct execution. If reuse looks promising, the dictionary supplies already computed results and calculates missing ones. Equal hashes alone never justify sharing a result.

## Three ways of reading the test

The nine new batches contained 13,952 inputs. The sum of the nine direct medians was 9.386 ms. E took 4.146 ms. A second run with a different seed gave 9.542 and 4.075 ms. That is 2.26× and 2.34× on this particular mix. The one-pass dictionary, best single fixed choice by total time, took 4.711 and 4.692 ms. E improved on those totals by 1.14× and 1.15×.

Choosing the fastest fixed method separately per batch gave 4.027 and 3.995 ms. E beat that choice on two cases per run. Its geometric mean against this stronger comparison was 0.916× and 1.004×. The [paired resampling intervals](intervals.json) for these scores span 0.904–0.927 and 0.932–1.013. They measure timing variation for these batches on this host.

A [geometry job](O/README.md) needed only eight expensive calculations for 96 orders. E cut 1,429 µs to 157 µs, while the one-pass dictionary took 151 µs. The [dock scheduler](P/README.md) tells the other side. Hashing calendars can cost more than finding open slots. E took 24.21 µs versus 11.71 µs direct. The second run came close to parity. E made between 48 and 64 calls across those rounds because its timing decisions changed.

## What about real files?

We took four operations from 192 Python files in an earlier public snapshot. In the first run E split identifier names 4.29× faster and parsed imports 2.27× faster than direct mapping. Rendering source lines and building file manifests both took about 40% longer. Caching everything had a lower sum of medians than E on both seeds. Neither input extraction nor tokenization was timed.

[Method F](F/README.md) scored highest among the automatic methods on both source runs and the first nine-case test. Reporting F as the original choice would use information unavailable at selection time. Its result suggests a separate experiment.

We used CPython 3.15.3 on one arm64 Mac, with two warmups and 13 balanced timed rounds per case. Each method occupied every timing position once and received a new list of inputs. These internal measurements demonstrate an opportunity to specialize ordinary software. They offer no guarantee for other programs, machines or input distributions.
