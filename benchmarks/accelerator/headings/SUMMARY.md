# A faster way to find headings on the first pass

The line `## C# ###` contains six hash signs with three different jobs. Two set the heading level. One belongs to the title. Three mark its end. Put that same line inside a fenced code example and it contributes no heading at all.

A scanner called **DL** handled those distinctions and beat the original regular expression in all **12 paired runs on CPython 3.13.18 and 12 more on 3.15.3**. Each run processed the same 2,003 held-out Markdown pages. The advantage survived the cost of loading the scanner from source.

## What changed?

The [reference](reference.py) adds a newline before the first line and uses a regular expression to collect possible heading and fence markers. It walks those matches in order, ignoring headings inside code examples.

[DL](entries/DL/candidate.py) starts by looking for a hash with Python's built-in string search. A page without one takes one search. Otherwise it keeps track of the next hash, triple backtick and triple tilde. If a fence comes first, it checks the indentation and searches for a closing run at least as long as the opening one. It can skip a block full of apparent headings without collecting them. It needs no imports.

The rules matter on malformed pages. A marker can follow up to three leading spaces. Three or more backticks or tildes open a fence, even if followed by text. Only the same character repeated at least as many times, with nothing after it except spaces or tabs, closes it. Four opening tildes and three closing ones leave the example open. Without a valid closer the rest of the page stays hidden.

Outside fences, one to six hashes need a space, tab or line end after them. The scanner trims spaces and tabs. It removes a closing run of hashes only if separated by a space or tab or if the title consists entirely of hashes. Only a line feed ends a line. A carriage return survives in a title and can invalidate a closer. Empty titles, duplicate headings, inline markup and Unicode stay in order.

## How the winner was chosen

All 15 candidates passed synthetic checks on both builds. On 980 [development pages](DEVELOPMENT.md), each ran 16 times per build. The [plan](PLAN.md) ranked each scanner by the weaker of its two median speedups. DL scored 1.67350x and 1.70893x. The closest rival, DB, scored 1.66053x and 1.69878x. DG lost 14 of 16 rounds on each build. Only the [frozen choice](selection.json), DL, advanced to confirmation.

## What the 24 pairs showed

Each confirmation run returned 7,584 headings across 2,003 pages, including two empty indexes. The [measurements](RESULTS.md) show median times for the whole batch.

| CPython | Reference | DL | Median paired speedup |
| --- | --- | --- | --- |
| 3.13.18 | 17.36 ms | 12.88 ms | 1.35069x |
| 3.15.3 | 16.92 ms | 11.89 ms | 1.42498x |

For each pair we divided the reference time by DL's time, then took the median of those ratios. Dividing the two displayed times would give a slightly different answer. Both paired medians had to exceed one. Even the smallest paired gains were 1.32023x and 1.34262x, respectively. The run order alternated to give each scanner six chances to run first per build.

Each observation used a fresh process on one Apple Silicon Mac. The source bytes and page strings were already in memory. Python's `re` module was still unloaded. The clock included compiling and loading the scanner, imports, regular expression setup and construction of the full ordered result. Interpreter startup, loading inputs, sending results and checking answers were excluded. Every answer matched a separate [line-by-line scanner](oracle.py).

No identical page appeared in both sets. All pages came from the same public repository, where documents share templates. Of the 2,003 confirmation pages, 1,070 were also targets in the [earlier link study](../real-docs/). Other projects can contain many more inline hashes that DL must reject. These runs measure one fixed collection on one machine.
