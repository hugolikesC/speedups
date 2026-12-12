# Fitting a high-precision mean into less memory

An arithmetic–geometric mean starts with two nonnegative numbers. Replace
them by their average and the square root of their product. Repeat until
they converge. Starting at 1 and 2, for instance, gives about 1.45679.
When the answer needs hundreds of thousands of binary digits, repeatedly
building a full product and taking its square root can consume much more
memory than the original pair.

The main result here is a measured reduction in that working memory. At
786,432 bits, the direct GMP calculation requested 1,011,512 bytes of live
numeric storage at its peak. The split calculation requested 462,048
bytes, about 54% less. There is a time cost. The direct method took a
median 312 milliseconds of CPU time versus 442 milliseconds for the
split method. Direct GMP was the fastest complete calculation by median
CPU time at all four tested widths. Use it when there is room for the
larger intermediate numbers.

## Where the speedup comes from

Think of the numbers as four very large digits each. Only the leading
part of their product is needed for the next approximation. Keeping ten
of the sixteen digit products is enough to bound the missing contribution.
A difference identity lets two diagonal terms do double duty and brings
the count down to nine. All four places where partial products are rounded
stay the same. The two versions therefore produce identical bytes, even
when a computation starts with one and resumes with the other.

On an arm64 Mac with GMP 6.3.0, the nine-product block beat the ten-product
block on 58 of 72 matched inputs. The median paired time ratios for the
product alone ranged from 1.044 to 1.110 across the four widths. The
square root and other work dilute that gain. The whole calculation at
786,432 bits had a median paired ratio of 1.037 in favor of nine products,
while at 196,608 bits the ratio was 0.992. The latter is a small reversal.
The computer was shared and the smallest timings were noisy.

## What the result guarantees

The geometric update uses a smaller square root and two corrections.
A proved error allowance covers omitted products, root rounding, and
every subsequent update. The integer interface returns two candidate
floor endpoints at the requested binary precision. When they coincide,
the integer is certified. Otherwise the two adjacent possibilities
remain explicit. The proof in [PROOF.md](PROOF.md) explains the guard
bits and why the iteration converges within 160 rounds. The full GMP
and split calculations can differ in low bits.

For a long computation the file interface saves both operands and the
current binary scale. A new state replaces the inactive slot before the
manifest changes. On restart, the controller checks the input, scale,
round, arithmetic family and checksums. A failed allocation leaves the
previous checkpoint available. The configured byte limit covers the
numeric arrays and GMP heap requests. Allow extra memory for the Python
controller, runtime, operating system and stack.

## Try it

The example runs offline and generates both operands locally.

Use a 64-bit POSIX machine with Python 3.9 or later, a C11 compiler and
GMP development files. In this directory, run the following commands.

```sh
python3 check.py
python3 bench.py --quick
python3 bench.py --report benchmark.json
python3 mean.py demo --bits 24576 --shift 65539 --seed 3 --through 8
python3 mean.py demo --bits 24576 --shift 65539 --seed 3 --resume --mode 10
```

The checks include independent integer bounds, exact full-product steps,
corrupt checkpoints, odd exponents and scale changes. The two demo
commands pause and resume a generated pair. To rerun the full benchmark,
use `python3 bench.py --json > local-results.json`. It times 18 pairs per
width in rotating method orders and verifies the outputs. Build time and
subprocess wall time are separate from native CPU time. See
[README.md](README.md) for the integer API, binary file format and
precision limits.
