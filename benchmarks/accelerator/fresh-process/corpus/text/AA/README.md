# Comparing benchmark language across neighboring pages

An editor can compare how nearby pages describe results. Split nonempty pages in path order into at most 64 evenly sized bands. In each band choose the first path suggesting benchmarks, comparisons, performance, results or timing, defaulting to the first page. Pair it with its first distinct linked page in the band, otherwise the next page or the preceding one at the end. A singleton stands alone.

Divide 128,000 bytes equally among selected pages. Clip prefixes at complete UTF-8 characters and lowercase ASCII letters. Each page gets overlapping substring counts for baseline, median, compared, versus, faster, slower, speedup and × in that order. Matches stay within that page. Code and links count too. Later text can be omitted. All-empty collections yield no queries.
