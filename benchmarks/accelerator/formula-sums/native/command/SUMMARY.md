# A formula in the same file as eight other calculations

A person planning a print run might have a short expression for the cost of each possible order. The press needs whole boxes. Prices change with the quantity. A program could add every individual quote, or a developer could derive an exact shortcut for that one question. [Packet 1.3](RELEASE.md) gives the person a third option. Put the sum and the numbers in a file, run the command once and read an integer.

## Four questions behind one operation

A changing price can often be added over intervals where the same rule applies. A rounded quantity such as whole boxes changes at regular crossings. Two such counts can be compared to decide when one schedule is ahead. Two independent choices can fill a grid, with straight lines marking which pairs fit a budget. The formula operation recognises these shapes and uses the corresponding arithmetic. It can share a launch with the eight existing operations.

The text uses a small language for integer sums. It cannot call arbitrary Python functions. A bad request prevents the program from printing earlier answers in the same packet. We [checked that behavior](validate.py) with 996 invalid requests, each following a valid one. For 3,220 valid formulas the program returned the expected result. A separate calculation added the individual terms in 1,545 of those checks.

There were 24 different candidate methods for each of three parts of the calculation. Two choices held first place on the second set of inputs. The third, which separates the formula into parts, lost ground. The [comparison](../RESULTS.md) includes the slower methods and a repeat for calls too short for a single clock reading.

## What did generality cost?

We wrote [24 planning questions](../examples) covering the four shapes. Each had a plain Python loop plus independent handwritten shortcuts in Python and Go. The Python formula reader was a further control. The tailored programs could assume they already knew the question. Both general tools had to read it from scratch.

When a fresh process read the input, the plain Python loops took 11.88× to 16.80× as long as Packet for the largest jobs. Those contained a million terms or a 1,600 by 1,200 grid. The general Python reader also skipped the long loops. It took 3.46× to 4.55× as long. On tiny inputs the ordinary Python programs still took roughly four times as long from launch. Process startup can dominate a short calculation.

The [compiled shortcuts](../compiled) were close from launch. Neither approach won consistently by 10%. With the inputs already loaded, each specialized program could skip the entire expression reader. For the largest size, the Go shortcuts used 5% to 10% of the time of the general command's calculation. Even the specialized Python code took only 37% to 46%. Keep a good tailored calculation if you have one.

## Would older jobs get slower?

We compared the earlier release and this one on 192 identical input files. It took 3,840 launches to cover both programs and both passes. Across each group the new version used 3.8% to 5.2% less time. That was below the threshold for claiming a gain. Individual results were mixed, including 55 losses among 384 comparisons. The executable grew by about 1.7%.

For the new questions we recorded 4,320 launches and 4,320 calculations with inputs in memory. We shuffled the order in blocks and used the median time for each question. A second pass reversed the order and changed the input seed. The [results](RESULTS.md) include both Python versions, [individual losses](TABLES.md) and the distinction between starting a program and using an existing one. File pages could be warm. Installation, preparing data and waiting for a batch were outside the clock.

The test used one Apple Silicon Mac and deliberately suitable questions. It measures what the supported arithmetic buys for this kind of work. Use a representative file of your own before changing how a program runs.
