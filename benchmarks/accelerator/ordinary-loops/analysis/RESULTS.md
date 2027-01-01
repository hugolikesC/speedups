# What an ordinary loop costs after analysis

[Selection plan](PLAN.md) · [Use the decorator](../../../../docs/loops.md) · [Previous results](../RESULTS.md) · [New functions](../further) · [Runner](measure.py) · [Records](measurements)

On 24 further functions the ordinary programs took 2.00× to 3.15× as long from a fresh launch on the largest mix. The lowest middle ratio, 1.098×, fell just below the target. Tiny jobs returned to the original function after analysis. Their ratios of 0.93× to 0.98× include that extra work.

With the interpreter and library modules already loaded, the large ordinary jobs took 207.2× and 175.8× as long as creating and applying a wrapper. Each pass selected shortcuts for 24 of 24 large jobs. No result was carried between calls. These functions were written to cover supported arithmetic. The results do not estimate how many functions in an arbitrary Python project would benefit.

## New functions from launch through exit

The control is the unmodified function. A ratio above one favors the wrapper. Require at least 1.10× for each of the four launch settings before recommending a size.

| Size | Empty first | Empty second | Prepared first | Prepared second | Meets rule |
| --- | ---: | ---: | ---: | ---: | --- |
| small | 0.983× | 0.939× | 0.961× | 0.932× | No |
| medium | 1.145× | 1.098× | 1.535× | 1.261× | No |
| large | 2.293× | 1.999× | 3.153× | 3.001× | Yes |

Small, medium and large refer to 8, 200,000 and 1,000,000 iterations. For the six grids the corresponding dimensions are 3 × 4, 640 × 480 and 1,600 × 1,200. The other eighteen functions cover a changing price, a rounded quantity or two competing rounded schedules.

## Differences by calculation

Each row covers six functions on the new set. Wins are individual medians in the four launch settings combined, for a total of 24 comparisons per row. The lowest ratio is the worst individual outcome, including any fallback.

| Size | Calculation | Aggregate range | Wins / ties / losses | Worst |
| --- | --- | ---: | ---: | ---: |
| small | rate | 0.90× to 0.97× | 4 / 0 / 20 | 0.735× |
| small | rounded | 0.95× to 0.99× | 3 / 0 / 21 | 0.846× |
| small | paired | 0.93× to 1.00× | 5 / 0 / 19 | 0.861× |
| small | grid | 0.90× to 0.98× | 2 / 0 / 22 | 0.862× |
| medium | rate | 1.07× to 1.31× | 23 / 0 / 1 | 0.994× |
| medium | rounded | 1.14× to 1.94× | 23 / 0 / 1 | 0.970× |
| medium | paired | 1.08× to 1.36× | 21 / 0 / 3 | 0.797× |
| medium | grid | 1.08× to 1.48× | 24 / 0 / 0 | 1.043× |
| large | rate | 1.81× to 2.88× | 24 / 0 / 0 | 1.356× |
| large | rounded | 2.06× to 3.10× | 24 / 0 / 0 | 1.734× |
| large | paired | 2.02× to 3.16× | 24 / 0 / 0 | 1.422× |
| large | grid | 2.10× to 4.58× | 24 / 0 / 0 | 1.803× |

## Complete measurements

Each time is the mean of 24 per-input medians in milliseconds. Each median uses three timings. Ratios use sums of medians. First includes analysis and wrapper creation. Wrapped reuses the analysis for that function, with the same checks on the current arguments. The original column uses the function with no wrapper. The initial wrapper column appears only on the development set.

The in-memory clock starts with the imports complete. Command times include launch, reading the same module and JSON parameters, importing the accelerator on the wrapped side, producing one exact answer and collecting the process. Files could remain in memory. Installation, making fixtures, preparing bytecode and verifying the output were outside the measurement. A tiny clock reading can have high relative variation.

### Further examples

| Pass | Setting | Size | Original ms | First ms | Wrapped ms | Initial wrapper ms | Original / first | Initial / first | First wins / ties / losses | Worst | Shortcuts |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | call | small | 0.00102 | 0.39063 | 0.00345 | — | 0.003× | — | 0 / 0 / 24 | 0.001× | 0 |
| 1 | call | medium | 25.42454 | 0.53799 | 0.07658 | — | 47.259× | — | 24 / 0 / 0 | 27.443× | 24 |
| 1 | call | large | 138.24700 | 0.66729 | 0.07609 | — | 207.176× | — | 24 / 0 / 0 | 87.302× | 24 |
| 1 | empty | small | 94.26155 | 95.89278 | — | — | 0.983× | — | 6 / 0 / 18 | 0.893× | 0 |
| 1 | empty | medium | 119.69847 | 104.58141 | — | — | 1.145× | — | 22 / 0 / 2 | 0.797× | 24 |
| 1 | empty | large | 251.49281 | 109.67816 | — | — | 2.293× | — | 24 / 0 / 0 | 1.378× | 24 |
| 1 | prepared | small | 47.26600 | 49.19723 | — | — | 0.961× | — | 5 / 0 / 19 | 0.846× | 0 |
| 1 | prepared | medium | 95.63420 | 62.31715 | — | — | 1.535× | — | 24 / 0 / 0 | 1.011× | 24 |
| 1 | prepared | large | 211.80247 | 67.16998 | — | — | 3.153× | — | 24 / 0 / 0 | 1.356× | 24 |
| 2 | call | small | 0.00086 | 0.42363 | 0.00337 | — | 0.002× | — | 0 / 0 / 24 | 0.001× | 0 |
| 2 | call | medium | 20.98914 | 0.63503 | 0.06173 | — | 33.052× | — | 24 / 0 / 0 | 19.544× | 24 |
| 2 | call | large | 118.59240 | 0.67459 | 0.07589 | — | 175.800× | — | 24 / 0 / 0 | 74.912× | 24 |
| 2 | empty | small | 97.94064 | 104.30879 | — | — | 0.939× | — | 1 / 0 / 23 | 0.735× | 0 |
| 2 | empty | medium | 120.32804 | 109.54836 | — | — | 1.098× | — | 22 / 0 / 2 | 0.993× | 24 |
| 2 | empty | large | 215.18171 | 107.62868 | — | — | 1.999× | — | 24 / 0 / 0 | 1.359× | 24 |
| 2 | prepared | small | 45.58434 | 48.88966 | — | — | 0.932× | — | 2 / 0 / 22 | 0.861× | 0 |
| 2 | prepared | medium | 72.10863 | 57.19203 | — | — | 1.261× | — | 23 / 0 / 1 | 0.970× | 24 |
| 2 | prepared | large | 171.40903 | 57.12095 | — | — | 3.001× | — | 24 / 0 / 0 | 1.542× | 24 |

### Prior examples used for development

The previous [descending example](../transfer/AY/workload.py) loses the oversized constant when the terms are added starting at the low end. The earlier wrapper called the original function on that example. This comparison measures the combined change, including the lower import cost. Do not attribute the total to either change alone.

| Pass | Setting | Size | Original ms | First ms | Wrapped ms | Initial wrapper ms | Original / first | Initial / first | First wins / ties / losses | Worst | Shortcuts |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | call | medium | 25.19543 | 0.51069 | 0.05928 | 1.46504 | 49.336× | 2.869× | 24 / 0 / 0 | 22.920× | 24 |
| 1 | call | large | 145.88261 | 0.55415 | 0.07144 | 5.56255 | 263.255× | 10.038× | 24 / 0 / 0 | 133.004× | 24 |
| 1 | empty | medium | 125.59400 | 108.33561 | — | 114.76915 | 1.159× | 1.059× | 21 / 0 / 3 | 0.873× | 24 |
| 1 | empty | large | 236.78394 | 103.31951 | — | 119.85426 | 2.292× | 1.160× | 24 / 0 / 0 | 1.585× | 24 |
| 1 | prepared | medium | 79.05707 | 54.96866 | — | 58.94972 | 1.438× | 1.072× | 24 / 0 / 0 | 1.105× | 24 |
| 1 | prepared | large | 207.84873 | 55.63373 | — | 64.16103 | 3.736× | 1.153× | 24 / 0 / 0 | 2.174× | 24 |
| 2 | call | medium | 21.28666 | 0.53451 | 0.05973 | 1.55428 | 39.825× | 2.908× | 24 / 0 / 0 | 12.314× | 24 |
| 2 | call | large | 119.48091 | 0.65596 | 0.07076 | 5.08181 | 182.147× | 7.747× | 24 / 0 / 0 | 81.092× | 24 |
| 2 | empty | medium | 122.66411 | 108.98347 | — | 112.91072 | 1.126× | 1.036× | 22 / 0 / 2 | 0.974× | 24 |
| 2 | empty | large | 218.53745 | 106.63319 | — | 114.89999 | 2.049× | 1.078× | 24 / 0 / 0 | 1.390× | 24 |
| 2 | prepared | medium | 66.62228 | 49.64607 | — | 49.97983 | 1.342× | 1.007× | 24 / 0 / 0 | 1.075× | 24 |
| 2 | prepared | large | 176.20965 | 57.33053 | — | 62.24245 | 3.074× | 1.086× | 24 / 0 / 0 | 1.721× | 24 |

## Verification

The 2,448 calls in memory and 3,456 fresh processes ran on one Apple Silicon Mac with CPython 3.13.18 and 3.15.3. The second pass reversed both the job and method orders within each setting. Each timed answer was compared with the original function. The separate [checks](check_new.py) also compare independent small calculations, exceptions, return types and changes to argument containers. They repeat compatibility cases without the small-input cutoff to expose errors that this cutoff could otherwise hide.

Run these commands in a trusted checkout. The first two use no new timings. For fresh results supply the paths to Python 3.13 and 3.15.

~~~sh
python3 -IBS -bb check_new.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
"$PY313" -IBS -bb measure.py --turn 1 --dest "$work/first.jsonl"
"$PY315" -IBS -bb measure.py --turn 2 --dest "$work/second.jsonl"
~~~
