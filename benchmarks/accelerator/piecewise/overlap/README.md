# Count the overlap of two changing rates

[Short report](SUMMARY.md) · [Results](RESULTS.md) · [Implementation](product.py) · [Application examples](apps) · [Specialists](custom) · [Boundary cases](edges) · [General method](../README.md)

A concert uses extra lights during one part of a show. The fixtures also switch to a brighter setting during a second period. Each second contributes the number of lights times the energy each light uses. To compute the total, it suffices to know how long each change lasts and how long both changes apply.

The [concert example](apps/D/workload.py) encodes its two schedules as integer quadratic conditions. The same calculation applies to headcounts and ticket prices, irrigation and tariffs, or units and inspection rates. Each factor must have exactly two constant branches, with a single comparison of a quadratic, linear or constant expression against zero. The two factors must form the entire product. Each input is an ordinary [piecewise tree](../README.md) and can be checked by the same validator.

## What the shortcut buys

Compared with the released 0.28.0 function, the checked version reduced the sum of medians from 168.418 to 98.041 microseconds on 24 problems of length 200,000 in the first pass and from 116.877 to 68.959 in the second. It won all 24 each time. It also won every comparison against that function on 24 short problems and 72 additional boundary problems per pass.

The choice of baseline matters. The direct loops took 4,423 and 4,177 times as long as the checked calculation on the long inputs. With only eight positions the loops won all 24 comparisons in both passes. Formulas written specifically for each application won at both lengths. At length 200,000 those formulas used about a quarter of the checked time. On 48 earlier applications where the shortcut did not apply, checking the shape and falling back added about 1% to total time on both passes. These results come from one Mac. This method remains an experiment.

## Include process startup

The [fresh launch comparison](LAUNCH.md) changes the seed and gives each method a separate Python process. The checked shortcut still beat all long loops, by factors of 1.277 and 1.226 overall. At length 200,000 the released function took 48.512 and 44.584 milliseconds per job against 49.503 and 45.133 for the shortcut. The small arithmetic saving did not produce a launch advantage over the released function. At length eight the loops were faster overall too.

The runner uses only trusted generated files and supplies the same expression to all four methods. The Python library is loaded from this checkout. Its two source files match the 0.28.0 release. The parent verifies exact output bytes. These commands verify the archived table or write new observations to separate files.

```sh
python3 -IBS -bb launch.py verify
python3.13 -IBS -bb launch.py measure --turn 1 --dest local-launch-1.jsonl
python3.15 -IBS -bb launch.py measure --turn 2 --dest local-launch-2.jsonl
```

## Why it works

Write the two factors as `p + d I` and `q + e J`. Each indicator is one on an exceptional set and zero elsewhere. For n positions, let A and B count the two exceptional sets and C their intersection. Expanding the product and adding over all indices gives

```text
(p n + d A) q + (p B + d C) e
```

For integer indices, a strict negative comparison becomes a nonpositive one after adding one. Reversing a nonpositive comparison uses its exact complement, obtained by subtracting the polynomial from one and swapping the two charges. This permits a positive leading coefficient. For a positive quadratic coefficient a, the nonpositive indices satisfy

```text
(2 a x + b)² ≤ b² − 4 a c
```

The integer square root of the right side determines the endpoints. A negative right side gives the empty set. A linear test yields a prefix after orientation. Equality can leave two isolated integral roots. Store the first as an interval of length one and the other as an optional point. Swap charges for inequality against equality. The shared count C includes the interval intersection, the points lying in the opposite interval and any shared extra point counted once.

The method uses a bounded number of integer operations. Their cost still depends on integer size. It never walks all n positions or consults a previous result.

## Repeat and audit

Run in this directory from a trusted checkout. The reference splits each quadratic into monotone regions and locates sign changes by binary search. The [first check](check.py) compares the implementation with that reference, the released calculation, exchanged factors, and direct enumeration for short inputs. It tests 14,400 generated problems and 72 individually derived large cases. The [second check](audit.py) includes 864 extra application inputs. It compares the direct loop, tailored formula, library and candidate on the same data.

```sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py check
python3 -IBS -bb audit.py verify
python3.13 -IBS -bb audit.py measure --turn 1 --dest local-1.jsonl
python3.15 -IBS -bb audit.py measure --turn 2 --dest local-2.jsonl
```

Each application uses seed 538661 plus the position in the [roster](../model.py). The generators and specialists were written for this comparison. All timings use in-memory trees. The measured functions receive no stored answer or precomputed intervals. Verification regenerates the inputs and expected answers, checks fingerprints and schedules, then rebuilds the table. Collect new timings separately to study a different machine.
