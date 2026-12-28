# When a fast JSON writer really helps

A queue of changing dictionaries looks simple until you time the complete job. The caller wants an immutable UTF-8 object after every update. A label can disappear, a Boolean can turn into an integer, and a price can move before a description. Reusing the wrong fragment can yield convincing output with the wrong meaning. The writer has to return the same bytes as a compact JSON encoder in insertion order, including quotes, control characters and non-ASCII text.

In the [first comparison](../RESULTS.md) our checked writer A looked slightly faster overall than direct orjson. Its advantage vanished on warm data in a follow-up. We went back to the costs of handling text. A copies each field into a temporary buffer and then copies the result into an exact bytes object. A long clean field pays for both copies even when the writer barely changes it.

## Two different costs

[Strings](../strings/README.md) checks 32 bytes together for controls, quotes and backslashes. A suspect group falls back to smaller checks and a table that spells out escapes. Short Unicode fields can go straight to the output buffer. [Reuse](../reuse/README.md) keeps at most 64 KiB of scratch and remembers where long clean prefixes belong. It copies those prefixes directly from the original strings when it assembles the reply. [Joint](../joint/README.md) combines the two ideas. A writer can keep old bytes in its scratch until cleared. Release makes no promise of erasure.

The [decision](CHOICE.md) used 37 known streams, one warmup and eight balanced rounds. We added the complete median times for each checked writer. Joint took 5.434 ms and Strings took 5.446 ms. Strings won 27 of the 37 individual comparisons with Joint. A few longer cases mattered enough to change the aggregate. The choice was close. We fixed Joint before opening the next five applications.

## Why the repeat matters

The [ten new streams](sealed/README.md) cover refrigerator readings, translation reviews, bicycle stations, ledgers and publications. Two seeds per design gave 2,904 replies and 1,460,338 output bytes. Every byte matched. The [first timing](RESULTS.md) put Joint at 0.923 ms and direct orjson at 1.972 ms, a ratio of 2.14. But one ledger stream ranged from about 99 microseconds to almost 11 milliseconds for orjson. In a small sample that kind of variation can move even the median.

In the [repeat](repeat/RESULTS.md) 18 fresh processes each measured Joint, A and orjson in balanced order. Each method got new dictionaries decoded from the same JSON. We compared the paired totals inside each process. Joint beat orjson in all 18 on the new records, with a median ratio of 1.466 and a range from 1.414 to 1.574. After warming the objects the median ratio was 1.437. Including a shared decoding step reduced it to 1.113. Against A the corresponding ratios were 1.078, 1.086 and 1.023.

Four separate [project exports](documents/README.md) turned 49 public Markdown files into 3,556 dictionaries. These inputs were public before selection and serve as a practical check. The repeat gave 1.921 against orjson for fresh records and 1.202 including decoding. Building the records from the files was outside both clocks.

## Where it stops helping

The [allocation traces](space/PY313.md) show why the position of a newline matters. With four 65,536-character values and a newline at the end of each field, a late escape allows Joint to defer most of each field. The peak was 262,355 traced bytes. Moving those newlines to the start raised it to 524,863 bytes for exactly the same output length. CPython can also retain UTF-8 copies on caller-owned strings.

This is a limited encoder for plain string keys and strings, signed 64-bit integers, booleans or null as values. It cannot replace a general encoder for nested data, floats or custom objects. The measurements used CPython 3.13 on one arm64 Mac. They support trying this path on similar records and timing the complete job.