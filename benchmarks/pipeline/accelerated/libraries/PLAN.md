# Compiled JSON library controls

[orjson](https://github.com/ijl/orjson) and [UltraJSON](https://github.com/ultrajson/ultrajson) can serialize many more shapes than a fixed-label writer. Test them on this particular output contract using their Python interfaces. The question here is the time to go from a label tuple and full scalar tuples to complete, sorted ASCII JSON lines. The cost of arranging input in the format a library expects is part of that question. The results cover only this interface and wire format.

Use the [44 original streams](../RESULTS.md) and the [44 additional streams](../next/PLAN.md). Keep the single new native choice from the latter study. No timing here affects its selection. These comparisons are supplementary. Use CPython 3.13 with orjson 3.13.0 and ujson 5.13.0 in a separate environment. Neither library is a dependency of the package or offline reports.

## Applicability comes first

Before timing a library, construct sorted pairs and demand exactly the reference bytes on every frame of a stream. For orjson, use its final-newline option. For UltraJSON, use ASCII escaping and disable forward-slash escaping, then append one LF and encode as ASCII. orjson emits UTF-8 and some Python strings have no UTF-8 encoding. Record the first mismatch or rejection. Exclude the *entire stream* for that library if even one line differs. Do not count the excluded stream as a win, a loss, or part of a speed ratio.

## Methods

Run a separate eight-way comparison for each library on compatible streams. Three controls are the application specialist, the original checked C writer and the Python Whole method. The fourth is the selected checked C writer. Four further paths use the external library. Prepare a list of sorted pairs each time, reuse the last complete document when possible, maintain a list of reusable row containers, or update just changed cells before serialization. Give the external library the lowest complete median among these four wrappers per stream. The implementations are visible in the [driver](compare_libraries.py).

Use the same excluded warm pass and eight position-balanced scored rounds, a new writer in every round, hashing seed 280173, comparison of every reply after the clock and retained output until release of the writer. Exclude imports and compilation. Report the number of compatible streams, first and complete times and aggregate ratios of summed medians. Keep the two library comparisons and the two sets of streams separate.
