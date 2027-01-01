# One sum, four shortcuts

A loop can hide an easy calculation. A packing charge may depend on the number of whole boxes. A kit may have limits on two types of item. A station may charge extra only when one counter leads another. In each case it is possible to add many charges at once. Finding the right formula and turning it into a list of coefficients can be the harder part for the person writing the program.

The new [formula interface](../../../docs/formula.md) accepts a short sum as text and a dictionary of integers. The text describes a calculation in a bounded language. It never runs as a Python program. A single call can reach four methods. They cover a changing price, a rounded quantity, a comparison between two rounded schedules or a grid with linear limits. The answer is an exact integer.

## How the choice is made

Count the ranges first. Two independent ranges describe a grid. Move the terms of each comparison to opposite sides to get a limit on the two coordinates. Strict integer inequalities move the limit by one. Equality needs both directions. One range with a comparison between two floors calls for the paired method. A quadratic condition on the index gives a few intervals. With no condition, a polynomial in the index and one rounded line can go straight to a rounded total.

The [selected reader](readers/BJ/parser.py) uses a trick for short arithmetic expressions. Put the coefficients in well separated positions inside one large integer. A power of the position variable shifts by four places per degree. The other variable shifts by five. Up through degree three the positions are distinct. Multiplying two integers can then combine many polynomial terms in one operation. A separate bound on coefficient magnitudes keeps signed carries from changing a neighboring term. When the bound or syntax is uncertain, the reader defers to the [reference](reader.py).

## Reading versus calculating

In the [reader comparison](RESULTS.md), 24 shortcuts competed with the reference. Across 72 additional inputs the syntax-tree reader took 2.31 and 2.55 times as long as the selected one. Several contenders finished very close together. On 10,152 further expressions, the selected method read 6,601 of the 6,630 valid inputs directly and left 29 to the reference. It declined all 3,522 invalid inputs. Those checks ran on six Python versions.

The [complete comparison](interface/RESULTS.md) used 24 additional applications, six for each calculation. The middle mix included 18 sums over 200,000 positions and six grids of 640 × 480. In a running interpreter, ordinary loops took 390 and 433 times as long as the public function. Starting with ready coefficients was still roughly four times as fast as reading the formula. If an application already has those coefficients, it makes sense to keep them.

## The cost of a new command

The largest mix used a million terms or a 1,600 × 1,200 grid. With empty bytecode directories, the loops took 2.70 and 2.59 times as long from launch. With prepared bytecode the same two ratios rose to 4.70 and 4.79. The reader change alone missed the 10% target across all four settings. The middle mix gained 1.24 to 1.72 times over ordinary loops.

At eight positions or a 3 × 4 grid, ordinary loops won every in-memory comparison in both passes. Building or checking a formula can take longer than simply calculating a few terms. For the larger jobs the main saving came from avoiding a long scan. A faster reader reduced the remaining work.

These are synthetic workloads on one Apple Silicon Mac. The two passes used different Python versions and reversed the order. Fresh processes read the same JSON and printed the answer. The clock included imports and process exit. Bytecode directories were either empty or prepared in advance. The system could keep files in memory. Installation and input generation were outside the measurement. Arbitrary loops and programs that must return every individual value need separate tests.
