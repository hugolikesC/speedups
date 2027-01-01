# When the first shelf is ten billion places away

Suppose an archive charges a flat fee for each shelf you rent, plus a little more for every step a cart travels from the entrance. You want the total for a block of 200,000 shelves. The block could start at shelf three. It could also start at shelf ten billion and three. Either way there are 200,000 prices. Why would starting farther away change the time a computer spends deciding how to add them?

Count along the block from zero. The first price is the fee plus the rate times the first shelf number. Each step adds one more unit of the rate. So the price rule has one constant and one slope. In fact, adding the first and last prices gives twice the average price. A small reader for arithmetic expressions can handle this job until that constant grows beyond a million. Then a different method can take over. It sums integer powers, including large constant terms, without visiting every shelf.

Version 0.41 could already calculate that answer. It would first load the general formula reader and ask it to try. The reader would examine the expression and turn it down. Then the power calculation would read the expression again. A Python process that started up to answer just this one question could spend much longer loading that machinery than doing the arithmetic.

There was a clue in the loop planner. It had already built a tree of the calculation to find the names in it. We kept that tree. Now, when a value other than the number of positions is large, the planner can try to expand a simple sum into powers immediately. On all 24 distant examples the updated engine got the right answer without loading four modules that usually handle formulas.

The delicate part was deciding when to do this. A huge starting value can disappear if the expression subtracts it again. A descending range can start at a very large number and end close to zero. Read backwards, that same range may fit the earlier method. With two descending ranges there can be four directions to check. The planner takes the early route only if the expanded polynomial rules out the earlier reader in every direction. If there is any doubt, the ordinary checks still run.

We paired two inputs for each of 24 programs. We changed the endpoints of the first range by ten billion and kept the rest the same. Sixteen programs visited positions along a line. Eight visited rectangles. With the larger inputs all 24 near examples used earlier methods, and all 24 distant examples used power sums. Both versions made the same decisions. This let us ask what it cost to reach the same answer by the same arithmetic.

With imports ready, the earlier version took 1.28 to 1.34 times as long on the distant group. That saved about 80 to 111 microseconds on the average job. Ordinary loops took 69 to 92 times as long as the new engine. Most of that much larger difference came from arithmetic already available in the previous release.

Starting a process changes the picture. With an empty bytecode directory, the new version saved about 12 to 13 milliseconds per distant job on Python 3.13 and six to seven on Python 3.15. With bytecode ready, the change was under four percent. We kept the first 3.15 run despite a file search overlapping part of it and published another pass on the same inputs so readers can see the variation.

Near zero, checking for a faster path could cost time. In one pass on Python 3.13 the older version finished the near group in about 88 percent of the time the new one took. At size eight plain Python beat the wrapper on every job at both origins. The results come from one Apple Silicon Mac and examples chosen to make this precise question visible.

For everyday use, check whether the function is a long sum and whether its coordinates can be large. A small call or an existing formula has little reason to pay for another reader. The next test let contributors choose their own algorithms for 24 questions. It found no shortcut at all.
