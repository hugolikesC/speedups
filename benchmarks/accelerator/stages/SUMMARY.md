# Reusing work when every record is different

An order identifier makes a whole record unique. The product family inside it may be shared by thousands of other records. A cache that looks only at whole orders will see no repeats. Splitting the work into two pure functions gives the program a second opportunity. Extract the family first. Then produce a description from the family. Reuse becomes possible even on the first list of orders the program ever sees.

The two new functions in [Speedups 0.21.0](../../../docs/first.md) expose that split. Both take a tuple and return the complete tuple of answers in input order. Each can share a whole answer for a repeated item or share just the last step when different items lead to the same intermediate value. Each lookup table holds at most 4,096 keys and lasts for one call. There is no training or saved state between jobs.

## Testing the second opportunity alone

In this study every original item was unique. We used 99 synthetic applications spanning all nine combinations of integer, string and byte inputs and intermediates. In half the batches every intermediate was also unique. In the other half each one occurred sixteen times. We shuffled the input records before calling any method. This meant a method could encounter equal intermediate values far apart. No method was told how many keys would repeat.

Each application faced three sizes, two patterns and five seeds, giving 2,970 batches on each of CPython 3.13.18 and 3.15.3. The five methods returned all expected answers on both builds. The [plan](PLAN.md) required both patterns in the main totals. Across that full mix the native implementation finished **1.62× and 1.64× faster** than composing the two functions with ordinary Python maps. It won 1,839 and 1,912 individual calls. That leaves more than a thousand losses on each interpreter.

## The big gain and its limits

On the 1,485 batches with shared intermediates, the native method won 1,445 and 1,441 times. Direct composition took 1.529 and 1.879 seconds in total. The native method needed 0.345 and 0.393 seconds. These give ratios of **4.43× and 4.78×**. With entirely unique intermediates, total time was close to even. The native method lost 1,091 and 1,014 individual calls in that half.

A stronger baseline matters. Preparing all the values, building a dictionary and computing each final answer once is already effective. On the shared cases, the native advantage over this dictionary was 1.18× and 1.22×. On the full panel the ratios fell to 1.108× and 1.008×. In the second run, one expensive job added 74.4 milliseconds against direct composition. Small differences in totals can depend on a few observations like this. Taking a median across seeds before adding times gave native ratios of 1.108× and 1.106× against the dictionary.

The portable API also gained against direct composition in total. It was much weaker against the dictionary, winning only 44 and 167 of the 2,970 calls. A general implementation checks types and preserves the order of errors. Our dictionary control can assume every callback succeeds and all intermediate values are valid keys. The application authors could also exploit what the records meant. Together their specialized methods took about half the native time.

## Applying the result

Use pure functions with immutable answers. The implementation can skip calls on equal plain integers, strings or bytes of the same type. This makes it unsuitable for functions that log an event per order, read changing state or depend on object identity. If the final step is cheap or the values rarely repeat, test the simple loop first.

The clock covers one complete call after imports on a shared Apple Silicon Mac. It excludes process and package startup. See the [result tables](RESULTS.md) for every application and the largest losses. The [local example](../../../examples/stages/README.md) compares fresh processes on calendar records and can also read a local event file.
