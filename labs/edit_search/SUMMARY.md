# Faster exact spelling and catalog searches

Type “Mira bg 12” and a search should find “Mira bag 12” even though
a letter is missing. If two entries share that label, their separate
positions matter. This tool returns every nearest tie, or every match
within a specified number of edits. It counts inserting, deleting or
replacing one Unicode code point as one edit. Results are ordered by
distance and then by original position.

The speedup comes from avoiding most comparisons. With a limit of two
edits, divide each catalog label into three nonempty pieces. At least
one piece must appear unchanged in any acceptable query. Even an
insertion between two pieces can be charged to just one side. The index
stores which labels contain each piece at each segment position.

The search can narrow the places where each match might occur. Imagine
counting edits as you move through the pieces from left to right. At
some point the number of pieces passed first becomes larger than the
number of edits used. The piece just passed must have been clean.
The preceding edits limit how far its position could have shifted,
and the remaining edits also constrain the end of the word.

Too-short words go through a direct scan. A small mask of the symbols
in each word supplies a second safe lower bound. Every surviving label
gets a distance check. For queries up to 64 code points, a machine
word updates many comparison cells together. Longer queries use a
narrow band of cells that can still lead to an acceptable result.
If no match is found within the indexed radius, an unrestricted nearest
search falls back to a full length-aware scan. This preserves exact
answers even for distant queries.

## What it saved

On an arm64 Mac, 128 searches within two edits of 40,960 synthetic
product labels allowed 2,683,052 comparisons after checking lengths.
The index selected 79,194 candidates. The symbol filter cut that to
6,161 distance calls. A well-optimized scan using the same symbol
filter and scorer needed 10,641 distance calls and still examined all
the length-eligible labels.

The warm indexed batch took 2.315 milliseconds versus 10.065 for that
stronger scan, a 4.35-fold speedup. A plain length-filtered scan with
the same native scorer took 85.392 milliseconds. Including catalog
construction and the first full batch, the index took 10.391 milliseconds
versus 15.475 for the stronger scan. Its extra tables occupied about
2.53 MiB. These are medians of six trials that rotated the method order
and checked every returned match.

A mixed batch of 96 unrestricted nearest searches invoked 12 fallbacks.
A warm index took 45.537 milliseconds for that batch, compared with
72.490 milliseconds for the scan using the same symbol masks.

A single query favored the scan, as did the 64-entry example. When all
labels had the same leading text, all 524,288 candidate visits survived
the index and it added overhead. A workload where every nearest search
needed the fallback also favored a direct scan. The measurements cover
generated short strings. Performance depends on the vocabulary, query
distribution and how often an index is reused.

## Try it

Use 64-bit Python 3.9 or newer on a POSIX system with a C++17 compiler.
The first call builds a native library unless one is supplied. In this
run the separate build and load took about 1.38 seconds combined.

```sh
python3 edit_search.py
python3 check.py
python3 bench.py --quick
python3 bench.py --report benchmark.json
```

The demo shows duplicate labels and Japanese text. The checks compare
results against an independent Python distance calculation, including
17,161 short word pairs, empty strings, Unicode and edits on segment
boundaries. Matching is case-sensitive and does no text normalization,
so accented letters and separate combining marks may differ. Run
`python3 bench.py --json > local-results.json` for the full comparison.
[README.md](README.md) explains the Python interface, proof, counters
and all six measured workloads.
