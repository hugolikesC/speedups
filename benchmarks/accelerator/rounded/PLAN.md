# One total with a rounded quantity

## What would count as useful?

A packing charge can include a partially full last box. Each additional item may affect the price as well as the capacity used. Summing a polynomial over individual items is an expensive way to obtain a single total when a rounded line describes all the changes.

Compare 24 exact Python methods with two different controls. Each application supplies an ordinary loop that computes only the terms it needs. Each transfer application also has a tailored solver that may take advantage of a short period, a fixed slope, sparse coefficients or another property of that application. The general methods receive only the five arguments. None may reuse earlier answers or prepare an index.

## Fixed before recording timings

1. Validate every general method on the same 4,224 problems. Compare with independent binomial interpolation, short loops and supplied answers. Check each specialist only on its own domain.
2. Use 24 initial applications, then 24 different applications, each at 8, 200,000 and 10¹⁵ positions. Use seed 722139 plus the zero-based application number for the initial set and 931771 plus the number for transfer. Generate inputs and prepare reference answers outside the timer.
3. Time the first call on each input in each of nine shuffled blocks. Each observation covers a single function call with the five arguments already available, including the return of the exact integer. No saved answers, no tuning on the input and no warm-up calls to the candidates. A Python interpreter and the imported functions are already available. Check the full result after every call. Reverse both job order and method order in the second pass. Use Python 3.13 and 3.15 for passes one and two respectively. These are two runs on one computer.
4. Choose the method with the lowest sum of per-job medians on the first pass over the initial 72 problems. Break ties by the published method order. Freeze that method for all other comparisons. Other rankings are diagnostic. All 24 methods were designed for this class of inputs. The second set tests transfer between applications. It is not a blind challenge.
5. Require at least 20× overall against application loops at 200,000 positions in both transfer passes, and wins on at least 22 of 24 applications in each. Keep the full small-input and specialist comparisons including losses. Report the sum of control medians divided by the sum of selected medians. Do not time a trillion-step loop or infer a speed ratio from extrapolation. Separate results will be needed for public input checks, source parsing and process startup.

## Check the inputs

From this directory in a trusted checkout, use Python 3.10 or later.

```sh
python3 -IBS -bb check.py
python3 -IBS -bb appcheck.py
```

The [reference](model.py) expresses a cubic on ten triangular sample points in the binomial basis. The [candidates](methods) use their own calculations. Both must agree. The loop controls in [applications](applications) and [transfer](transfer) implement the application directly. [Specialists](specialists) may rely on their matching transfer generator. The [source examples](forms) are reserved for a later interface test.
