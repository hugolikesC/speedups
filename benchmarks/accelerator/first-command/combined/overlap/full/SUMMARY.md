# The second copy of a request can be cheaper

Suppose two teams ask for exactly the same calculation in one file. An ordinary batch program pays to read, check, solve and format the request twice. The second answer must still appear in the right place. But if each operation is deterministic and has no side effects, the program can keep the bytes of the first answer until it finishes the file. A third copy costs one more write.

This experiment used packets of up to 128 lines covering six kinds of calculation. A line can describe a sum across two tables, a nested range, repeating updates, weighted paths, a conditional rate or a rounded charge. Nothing about any previous file is available when the program starts. The only opportunity comes from a repeat inside the current input.

## Find the right earlier line

The simplest reference keeps a map from each line to the first position where it appeared. We tried 24 alternatives. Short packets leave room for a different approach. Take the low byte of each line's length and use it as the index into a small table. Every entry points to a chain of candidate lines. Check the full length, then compare the actual bytes. Most lines of different lengths never need a detailed comparison.

Many long lines of identical length could make repeated scans expensive. For these, the selected method records positions where two lines differed. Each comparison at such a position takes the search down one branch of a tree. Identical lines always take the same branches. At a leaf, a full comparison confirms equality. If a byte differs, it supplies a place to split the branch for the next lookup.

The packet limit matters. A position from zero to 127 fits into seven bits, leaving the eighth bit to mark a leaf. A bounded table works without requesting storage for each distinct line. The method still has bad cases. A packet of 128 different short lines with one common length could take 8,128 comparisons.

## Measure the work that disappears

The map took 4.967 and 5.051 times as long as the selected method to group the second set of packets. That was a comparison between two ways of finding duplicates. The original command simply solved every line. To see whether adding any grouping was worthwhile, we had to compare the two complete programs.

The new version records the end of each answer in its output buffer. On a match it copies the earlier slice through the usual size check. Requests that differ even in spacing are processed independently. An invalid line still stops the packet. The program cannot print a partial list before a later error, and a repeated answer still counts toward the output limit.

With input and output in memory, the original version took 2.059 and 2.070 times as long on modeled demand. Sharing won all 96 comparisons on each pass. Cycling just eight requests produced a much larger effect. The added checks cost about one to two percent when every line differed. These test frequencies are models, so results in a real queue will depend on what people actually request.

## The launch changes the decision

We repeated the comparison by starting the programs separately for each packet. On modeled demand the average saving was 4.49 percent in one pass and 5.95 percent in the other. A faster launch was also visible on packets where no work could be shared. That makes it hard to attribute the difference to the proposed change. The first pass missed the five percent threshold we chose before timing.

The experiment checked 967,680 printed answers across both comparisons. The evidence favors sharing inside a running process when duplicates occur. It leaves the launch recommendation unchanged. Packet 1.1 remains available as the original baseline.

For perspective, sharing saved about 150 microseconds per modeled packet in memory. A fresh launch took about nine to ten milliseconds in total.

[Complete measurements](RESULTS.md) · [Grouping study](../RESULTS.md) · [Packet guide](../../RELEASE.md)
