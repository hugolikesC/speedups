# When fewer weight masks make filtering faster

For 16,387 synthetic orders with four recurring rates, folding 19 weight masks into three cut a fresh 48-filter batch from **1,087 to 252 µs in Python** and from **175 to 66 µs in C++**. Both comparisons use the same [packed filtering kernels](native/README.md) before and after changing how the weights are stored.

## Try it

Run `python3 -B challenge.py` from this directory with Python 3.10 or later. To include the optional native comparison on macOS or Linux, build a local library first.

~~~sh
out=$(mktemp -d)
if [ "$(uname -s)" = Darwin ]; then export SDKROOT="$(xcrun --show-sdk-path)"; fi
c++ -std=c++17 -O3 -Wall -Wextra -pedantic -shared -fPIC native/bitgroups.cpp -o "$out/bitgroups.so"
python3 -B challenge.py --native "$out/bitgroups.so"
~~~

## What changes

A mask marks the rows that pay a given amount. Add amounts on identical masks. If rows on opposite sides of a mask pay `a` and `b`, charge every row the smaller amount and put the difference on the more expensive side. With at most eight price classes, [the code](challenge.py) also tries one mask per price above the minimum. It stops splitting classes as soon as this cannot save masks.

For more varied prices, the first 64 amounts can suggest a common unit. The code confirms the greatest common divisor on **all** amounts. Blindly dividing can turn six variable masks into seven, as one regression shows. Instead, count the bit positions that vary in the sample. Each needs a mask in the original representation. Divide only if the largest quotient needs fewer bits than that count, then restore the factor to the coefficients.

These steps preserve every amount and **never increase the number of variable masks**. They can still cost time. The code uses the internal weight representation of `Panel`. The native limit of 2⁶⁴ − 1 for the total still applies.

## Where it pays

Each numeric cell gives **original → folded** for 48 filters. Times are median process CPU microseconds over five shuffled rounds on arm64 with CPython 3.15.0 and Apple Clang 21. Setup starts with integer tuples and includes packing. Cold measures setup and the first batch together. Warm measures a second batch of newly drawn filters. Input generation, compilation, initial library loading and comparisons are outside the timers.

| Prices in millionths | Kernel | Masks | Setup | Cold | Warm |
|---|---|---|---|---|---|
| Four rates | Python | 19 → 3 | 4,260 → 4,352 | 5,337 → 4,645 | 1,087 → 252 |
| Four rates | Native | 19 → 3 | 4,744 → 4,747 | 4,925 → 4,829 | 175 → 66 |
| Whole cents | Python | 22 → 12 | 4,368 → 5,186 | 5,583 → 5,929 | 1,205 → 715 |
| Whole cents | Native | 22 → 12 | 4,468 → 5,599 | 4,693 → 5,736 | 192 → 123 |
| Metered | Python | 26 → 26 | 3,922 → 4,155 | 5,258 → 5,572 | 1,410 → 1,389 |
| Metered | Native | 26 → 26 | 4,388 → 4,384 | 4,616 → 4,601 | 207 → 204 |

Whole-cent invoices took longer cold. Metered charges varied down to a millionth and offered no mask savings. **A direct scan won for one and four filters** on the four-rate orders. At four it took 3,334 µs against 4,180 for the quickest cold index. At eight the index won, 4,394 against 6,310 µs. These crossover points depend on the workload.

Each order has 12 flags, one of four regions and membership in zero, one or both reporting groups. A separate row scan checks every count and sum for both batches. Further checks include empty selections, conflicting predicates, 64-bit boundaries, an off-grid final charge and every subset of seven rows with a 181-bit offset.

The [original native tests](native/README.md) also passed 33,351 count and sum comparisons per backend. All seven published checksums matched. The rare-filter speedup on rerun was 11.90× versus the recorded 15.83×. Python again won the 64-row case.
