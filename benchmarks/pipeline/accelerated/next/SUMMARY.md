# Two changes that made the checked writer faster

A fixed set of field names turns out to be enough information to skip much of the work in repeated JSON exports. Sorting the labels once is easy. The harder question is what to do with a stream of complete tuples when the caller supplies no edit list. We have to look for changes, check every input and keep all previous replies valid. The stream might contain mostly identical dashboards or an entirely new set of values each time.

Our [first native writer](../native/README.md) lost to the fastest direct method in ten of 44 streams. We reused all 44 as development data, including the losses. Five variants addressed different costs. One improved the handling of plain ASCII, one focused on numbers, one changed how escaping was called, one changed label ordering and one tried to reuse repeated strings. We also tried the ASCII and number changes together.

## The change inside the loop

A printable ASCII string with no quote or backslash needs no escaping. The new writer checks a machine word at a time and copies the content between quotes directly into the reply. It takes a different path for controls, characters outside ASCII and escapes. The [boundary test](portable/README.md) tried all 16,384 ordered pairs of ASCII characters at each of three positions, including a pair straddling the end of a word.

For an integer the writer calculates how many characters it needs, including a possible minus sign, then writes digits in pairs into the output. When replacements keep the same widths, it can copy the last document and overwrite just the changed numbers in the copy. A change from 9 to 10 and another from 10 to 9 cancel in total size but move an intervening field. Testing each width separately prevents corruption. Failure partway through a batch leaves the old answer intact.

## The decision before testing

On CPython 3.13 the original writer took 11.365 ms in the development comparison. The ASCII change took 9.391 ms. The number change took 9.983 ms. The [combination](combined/README.md) took 7.910 ms. We [published the decision](CHOICE.md) and the source hashes before opening the new application generators. The same source now ships in the [optional extension](../../../../docs/fastrows.md).

Eleven authors supplied two new scenarios and a specialist writer for each. We ran two seeds per scenario with the binary already loaded. A complete pass returned 5,726 documents and 15,984,508 bytes. We retained every reply through the end of its stream and checked the exact bytes. Construction, all calls and writer release were timed. One warm pass preceded eight balanced rounds. The totals below are sums of stream medians.

On [44 new streams](RESULTS.md) the old and new writers took **15.132 and 5.449 ms** on CPython 3.13. On 3.15 the times were **15.799 and 5.658 ms**. The combination won all 44 comparisons on each runtime. Give each stream the fastest of its specialist and two general direct writers and the picture changes. The combination won 30 of 44 on each version and was about 2.7 times slower in its worst case. All measurements used one arm64 Mac. A [full program test](transfer/RESULTS.md) found a smaller saving. With the same hand calculator the old writer took 57.117 ms in total on 3.13 and the new one took 56.027 ms.

## What do library comparisons mean?

We asked two [compiled libraries](../libraries/RESULTS.md) to produce the same sorted ASCII array of pairs with its final newline. We included arranging values as pairs and let each library use its best of four wrappers per stream. On CPython 3.13 the new writer was 3.93 times faster in total on 34 compatible orjson streams and 12.28 times faster on all 44 UltraJSON streams. Ten other orjson streams produced different bytes and were excluded. This workload favors a reusable layout. A program that already has the dictionary it needs and wants a UTF-8 object has a different job. Measure that job directly before choosing a writer.
