# Comparing 3,439 documents in one command

Suppose you want to compare the headings in every document with those in every other folder. Counting the headings in each file is straightforward. Now you need to score each pair, and 3,439 rows become 11,826,721 possible comparisons. In a [test of heading coverage](BW/README.md), a Python loop took 1.434 and 1.112 seconds. A checked query using the same arithmetic took 60.908 and 57.479 milliseconds. A specialist written for this one calculation was faster still, at 53.648 and 51.276 milliseconds.

## The arithmetic behind the time

Give two documents h and k headings and n and m lines. The score adds the square of `h*m - k*n` for every ordered pair in different folders. Two readings of the same heading density add zero. For instance, one heading in four lines compared with two in eight gives zero. Change the second document to six lines and the pair contributes four. This score gives longer documents greater weight and avoids dividing by the length of an empty file.

A programmer could expand the square on paper. Hold one document fixed. The terms involving the other document require only three totals, the sums of squared headings, squared line counts and headings times lines. Keep the totals for all documents and each folder. Subtracting one folder’s values removes that folder’s contributions. The [specialist](BW/workload.py) uses that reasoning directly. The general accelerator works from a restricted expression and decides how to combine fields and filters during the call.

## Moving beyond one favorable example

The [24 questions](../TRANSFER.md) used numerical descriptions of a fixed public version of this project. They covered page and folder sizes, link counts, line lengths and other measures. These are constructed tasks using real metadata. The question writers had the schema and used generated test rows. They did not see the extracted tables. Each supplied an ordinary Python generator and a more efficient calculation for that question.

We compared four commands per question. The first evaluates the ordinary generator. The second passes its formula as a string to the [checked package](../../../../docs/sums.md). The third uses that interface with prevalidated input, skipping the row checks. The fourth calls the specialist. Each command starts a fresh Python interpreter, reads the same JSON file, creates tuple rows, performs one calculation and prints one integer before exiting. The timer includes imports, building any lookups and writing the answer.

The first pass used CPython 3.13.18 and the second used 3.15.3 on the same Apple Silicon Mac. We reversed both question order and the order of commands within each question. Five separate starts per method supplied a median for each question. Every one of the 960 commands gave exactly the expected output. Preparing the data and installing the package were outside the clock. The operating system could retain file pages.

A document appears on both sides of a self-comparison. A command receives two lists and has to discover any useful equality itself. The [input description](../DOCUMENTS.md) records how links, files and folders became rows and which Git revision supplied their contents.

## What the user gets

The checked method beat all 24 ordinary loops in both passes. The sums of their medians fell from 10.762 to 1.497 seconds and from 8.638 to 1.312 seconds. That is 7.189× and 6.584× in aggregate. Even the smallest advantage was over threefold. Skipping the field checks helped in total in one pass and lost in the other.

Against specialists the checked command won just one and four comparisons. A user with a good implementation of a fixed report has a reason to keep it. A user asking an unfamiliar question can get much of that speed from a single expression, provided the calculation fits the language. The [other whole-command comparison](../RESULTS.md) records how frequently a short direct loop still wins on smaller inputs.
