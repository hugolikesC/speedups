# When a first scan wins and prepared scans lose

The new heading scanner won all 24 paired rounds on [2,003 Markdown pages](../headings/RESULTS.md). A second test found a very different result on a document full of inline code. With both implementations ready to use, the original scanner needed about 92 microseconds per page on CPython 3.13.18. The new one needed about 1,400 microseconds. Both returned the same headings. One measured advantage had turned into a slowdown of roughly fifteen times.

The difference matters to anyone choosing code for a command line tool or an editor. A short script may need an answer before it has imported a single library. An editor may load its libraries once and scan pages all afternoon. Which cost deserves attention depends on how the caller uses the code.

## Three clocks and fifteen awkward pages

The [plan](PLAN.md) fixed the scanners and comparison before timing. Each case had an opening, a repeated piece of text and an ending. We repeated the middle enough times to reach 65,536 UTF-8 bytes or more. The fifteen cases included headings with strange spaces, empty titles, long code fences and rows of color samples. They were deliberately constructed to stress the scanner. Their frequency in ordinary documents is unknown.

The reference uses a regular expression to find lines that could open a heading or a code block. DL searches directly for hash signs, backticks and tildes. It can skip long stretches with none of them. A hash sign in a color value or an inline code sample can send it to check a line that cannot possibly be a heading.

For each case and interpreter we measured three conditions. Cold starts with source and text in memory. It includes compiling the implementation, any library imports and one complete scan. Loaded makes Python's regular expression library available to every method beforehand. It still charges for compiling the scanner and its pattern. Prepared loads both kinds of code before the clock and measures eight complete scans of the same page. Each answer stays live for validation. We exclude interpreter startup, reading input and checking results in all three conditions.

## What changed when setup moved

The [tables](RESULTS.md) compare CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. For each condition, page and build, we took the median of six paired ratios of reference time to DL time. Each of the six possible orders of the three methods appeared once. Every measurement used a fresh child process. There were 1,620 measured launches across both interpreters.

When the reference had to import the regular expression module, DL won all 30 comparisons. When the module was already loaded, DL won two. With both scanners prepared it won four. Across all 90 comparisons, 20 had a paired median ratio at or below 0.50. That means at least twice the wait with DL. No incomplete primary comparison was dropped.

Look at the [color swatches](cases/DO/case.json). A fresh scan including imports favored DL by 1.90 and 2.17 times. With both scanners prepared, the same page took 1,614 and 1,208 microseconds per scan with DL against 164 and 173 with the reference. The [almost complete fence](cases/DF/case.json) went the other way. With the code ready, the paired ratios still favored DL by 7.67 and 7.99 times.

## Can a quick count choose well?

We tried a [rule](gate.py) that checks for a hash sign and counts possible markers near the beginning. It routed thirteen cases to the reference and two to DL. The rule needed to halve DL's time on every severe loss and stay within ten percent of DL elsewhere. It missed 33 targets. On a fresh script choosing the reference can reintroduce the entire import cost.

A better trial would separate short scripts from applications that have already paid for imports. First choose the relevant clock, then test on complete documents from a different project. Keep dense marker cases in the trial so a good overall result cannot hide an expensive mistake.
