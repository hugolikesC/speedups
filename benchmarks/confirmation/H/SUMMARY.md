# When does a repeated calculation pay for its lookup?

An array calculation skipped 892 of 1,800 calls and still took 3.2% longer. A much smaller batch of 96 grid problems finished 2.89 times as fast with a dictionary. The difference comes from what a hit avoids and what every row must pay to find a hit.

These four synthetic workloads compare a direct list comprehension with a fresh dictionary. Both return one exact integer per position in the original order. On a miss the dictionary calls the function on the original object and stores the answer, including zero. On a hit it reuses the earlier result. No entry survives a batch.

## Median batch time in microseconds

| Calculation | Items | Distinct keys | Direct | Dictionary |
| --- | ---: | ---: | ---: | ---: |
| Tile contrast | 2,048 | 32 | 1,323.50 | 158.25 |
| Morton code | 2,048 | 2,048 | 1,080.46 | 1,275.83 |
| Signal excursion | 1,800 | 908 | 751.67 | 775.83 |
| Grid paths | 96 | 12 | 80.50 | 27.88 |

### Repeated tiles

A small atlas supplies 4 by 4 grayscale tiles. Each occurrence has fresh bytes, so a table must recognize equal contents across objects. The contrast score is 16 times the sum of squared intensities minus the square of their sum. This equals the sum of squared differences over the 120 unordered pixel pairs. The checker uses that second formula. Both solid fills score zero even though their keys differ.

With just 32 tiles to evaluate, the dictionary avoided 2,016 calls. Direct time divided by dictionary time was 8.36. Each lookup replaces a loop over 16 intensities on a hit.

### A scan without repeats

Each eight-digit hexadecimal string encodes two unsigned 16-bit coordinates. Spreading the bits of x into even places and y into odd places gives the Morton code. The independent check repeatedly quarters the grid and appends the selected quadrant as a base-four digit.

The scan covers a 64 by 32 rectangle exactly once. Every lookup missed. The dictionary stored all 2,048 answers and took 18.1% longer. This is the same batch size as the atlas, with a very different outcome.

### A changing signal

The first 600 windows draw from eight quiet patterns. They give way to 900 higher-amplitude windows before 300 quiet windows return. This models a quantized signal that moves between idle and active periods. A sample from the beginning sees much more repetition than the middle.

Each window is a mutable list. The key copies all 16 signed readings into a tuple. The calculation tracks the largest sum over a contiguous interval, resetting the running sum when it goes negative. An empty interval scores zero. The check sums every interval separately. Copying and hashing a key even on a hit leaves little room to improve on the short scan.

### Symmetry in a small batch

All 96 endpoint tuples are distinct. On an open square grid the number of shortest routes depends only on the two absolute displacements. Reversing directions or swapping axes gives the same answer. Sorting those two distances gives 12 keys, each used eight times.

The function uses a binomial coefficient to choose which steps go along one axis. The checker builds counts cell by cell from the two neighboring counts. Avoiding 84 large integer calculations saved about 53 microseconds per batch, even after computing the key for every route.

## Reproduce the comparison

Run `python3 -B check.py --seed 271828 --timings` with the standard library. The table uses 11 shuffled rounds on CPython 3.15.0, recorded in `measurements.csv`. Each method gets fresh inputs. Timing includes dictionary creation, projection, function calls and output construction. It excludes fixture construction and checks. Ratios use unrounded medians. The dictionary won all 11 rounds for tiles and paths and lost all 11 for the other two.

The idle patterns are deliberately regular. Actual sensor noise, key costs and interpreter versions can change the balance. These measurements describe the two fixed methods on one generated sample.