# Read a sum and choose a calculation

[Plan](PLAN.md) · [Reference](reader.py) · [Shortcuts](readers) · [Test cases](cases) · [Reading measurements](measurements)

[BJ](readers/BJ/parser.py) had the lowest sum of per-input medians on the first set in pass one. Across 72 additional inputs, the reference took 2.307× and 2.545× as long to read the formulas. The selection cleared the 1.10× requirement across both passes.

The output of this step is a request for an exact calculation. Each measurement starts with the formula string and a dictionary. It includes parameter checks, a shortcut attempt where applicable and a full read by the reference if the shortcut declines. Arithmetic execution, imports and process launch are outside the clock. No plan or answer is reused.

## Reading times

CPython 3.13.18 ran first on an Apple Silicon Mac. The second pass used 3.15.3 on the same machine with input and method orders reversed. Each time is the mean of per-input medians over seven shuffled blocks. Ratios above one favor the selected method. Counts and the low and high ratios refer to individual inputs.

| Pass | Group | Calculation | Reference µs | Selected µs | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | applications | all | 173.062 | 70.351 | 2.460× | 72 / 0 / 0 | 2.028× | 5.940× |
| 1 | applications | rate | 150.975 | 65.725 | 2.297× | 18 / 0 / 0 | 2.044× | 2.605× |
| 1 | applications | rounded | 114.301 | 48.345 | 2.364× | 18 / 0 / 0 | 2.028× | 2.916× |
| 1 | applications | paired | 218.801 | 81.442 | 2.687× | 18 / 0 / 0 | 2.296× | 5.940× |
| 1 | applications | grid | 208.174 | 85.891 | 2.424× | 18 / 0 / 0 | 2.102× | 3.118× |
| 1 | transfer | all | 198.856 | 86.208 | 2.307× | 72 / 0 / 0 | 1.856× | 2.878× |
| 1 | transfer | rate | 207.590 | 88.928 | 2.334× | 18 / 0 / 0 | 2.154× | 2.878× |
| 1 | transfer | rounded | 136.428 | 59.949 | 2.276× | 18 / 0 / 0 | 1.856× | 2.787× |
| 1 | transfer | paired | 177.542 | 77.588 | 2.288× | 18 / 0 / 0 | 1.971× | 2.684× |
| 1 | transfer | grid | 273.863 | 118.366 | 2.314× | 18 / 0 / 0 | 2.055× | 2.712× |
| 2 | applications | all | 135.026 | 53.266 | 2.535× | 72 / 0 / 0 | 2.033× | 3.218× |
| 2 | applications | rate | 114.465 | 46.963 | 2.437× | 18 / 0 / 0 | 2.178× | 2.912× |
| 2 | applications | rounded | 90.919 | 37.905 | 2.399× | 18 / 0 / 0 | 2.033× | 2.787× |
| 2 | applications | paired | 165.875 | 61.197 | 2.711× | 18 / 0 / 0 | 2.551× | 3.218× |
| 2 | applications | grid | 168.845 | 67.000 | 2.520× | 18 / 0 / 0 | 2.141× | 2.883× |
| 2 | transfer | all | 159.534 | 62.684 | 2.545× | 72 / 0 / 0 | 1.958× | 4.064× |
| 2 | transfer | rate | 183.903 | 71.155 | 2.585× | 18 / 0 / 0 | 1.958× | 3.936× |
| 2 | transfer | rounded | 101.180 | 40.252 | 2.514× | 18 / 0 / 0 | 2.170× | 3.985× |
| 2 | transfer | paired | 138.653 | 55.192 | 2.512× | 18 / 0 / 0 | 2.013× | 3.045× |
| 2 | transfer | grid | 214.400 | 84.136 | 2.548× | 18 / 0 / 0 | 2.012× | 4.064× |

## Selection

The first column of times sums all 72 initial medians in pass one. The next two columns average the 72 additional medians per pass. Coverage counts how many of 144 inputs the shortcut read directly. The original reader handles all inputs itself.

| Method | Selection sum µs | Other inputs, first µs | Other inputs, second µs | Coverage first / second |
| --- | ---: | ---: | ---: | ---: |
| [BJ](readers/BJ/parser.py) | 5065.247 | 86.208 | 62.684 | 144 / 144 |
| [CJ](readers/CJ/parser.py) | 5082.790 | 86.722 | 64.126 | 144 / 144 |
| [AN](readers/AN/parser.py) | 5115.966 | 86.595 | 63.267 | 144 / 144 |
| [BT](readers/BT/parser.py) | 5233.042 | 91.703 | 65.627 | 144 / 144 |
| [CR](readers/CR/parser.py) | 5254.125 | 89.598 | 65.939 | 144 / 144 |
| [BW](readers/BW/parser.py) | 5264.708 | 90.089 | 64.908 | 144 / 144 |
| [BU](readers/BU/parser.py) | 5275.171 | 89.115 | 66.729 | 144 / 144 |
| [BP](readers/BP/parser.py) | 5389.000 | 90.304 | 66.446 | 144 / 144 |
| [BD](readers/BD/parser.py) | 5420.165 | 90.190 | 64.787 | 144 / 144 |
| [BY](readers/BY/parser.py) | 5533.874 | 89.637 | 66.619 | 144 / 144 |
| [AM](readers/AM/parser.py) | 5536.673 | 94.938 | 68.562 | 144 / 144 |
| [BH](readers/BH/parser.py) | 5550.411 | 88.003 | 65.391 | 144 / 144 |
| [AY](readers/AY/parser.py) | 5600.666 | 93.722 | 69.674 | 144 / 144 |
| [BQ](readers/BQ/parser.py) | 5666.829 | 95.128 | 67.054 | 144 / 144 |
| [CI](readers/CI/parser.py) | 5675.746 | 90.352 | 66.324 | 144 / 144 |
| [BO](readers/BO/parser.py) | 5842.455 | 98.962 | 70.738 | 144 / 144 |
| [CO](readers/CO/parser.py) | 5930.749 | 96.396 | 69.144 | 144 / 144 |
| [V](readers/V/parser.py) | 5931.123 | 102.321 | 72.895 | 144 / 144 |
| [R](readers/R/parser.py) | 5943.539 | 95.995 | 68.213 | 144 / 144 |
| [AS](readers/AS/parser.py) | 6118.874 | 102.571 | 74.030 | 144 / 144 |
| [AA](readers/AA/parser.py) | 6256.206 | 101.672 | 71.741 | 144 / 144 |
| [D](readers/D/parser.py) | 7121.749 | 114.759 | 77.650 | 144 / 144 |
| [G](readers/G/parser.py) | 7390.038 | 119.660 | 87.067 | 144 / 144 |
| [AE](readers/AE/parser.py) | 7641.333 | 127.431 | 97.156 | 144 / 144 |
| [Original](reader.py) | 12460.497 | 198.856 | 159.534 | 144 / 144 |

## Checks

Both passes together recorded 50,400 timed reads. Every returned request matched the expected value, down to the types of its fields. The separate [examples](examples.py) check 528 application inputs and 144 known examples. At small sizes they also use a point interpreter. The [reader tests](screen.py) cover extra parentheses and spaces, rounded quantities, signs, unused parameters, changed arithmetic and incomplete inputs.

Pass 1 checked 2,051 valid and 1,691 invalid expressions before timing. Methods excluded in this pass numbered 0.

Pass 2 checked 2,051 valid and 1,691 invalid expressions before timing. Methods excluded in this pass numbered 0.

## Second check

Before integration, [10,152 additional examples](extra.py) were tried on CPython 3.10 through 3.15. Of 6,630 valid inputs, the selected reader handled 6,601 and declined 29. Every directly handled request matched the reference. All 3,522 invalid inputs were declined. The runner-up was close on the first comparison. A different input mix could change the order.

## Replay

Run these commands from the study folder. Use separate paths for new measurements.

~~~sh
python3 -IBS -bb examples.py
python3 -IBS -bb screen.py
python3 -IBS -bb extra.py BJ
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb measure.py --turn 1 --dest "$work/one.jsonl"
python3.15 -IBS -bb measure.py --turn 2 --dest "$work/two.jsonl"
~~~
