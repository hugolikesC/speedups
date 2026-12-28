# Shelf codes for numbered packing boxes

A packing line assigns consecutive box numbers to shelves with four rows
of eight slots. Both numbers and shelf codes start at zero. Box 900 goes
on shelf 28, which covers boxes 896 through 927. A missing scan leaves a
gap in the list of scans and has no effect on the assigned locations.

Each input is a plain integer from 0 through 1,000,000,000,000. The sample
generator starts a run at a 900-box lot boundary and takes up to 8,192
consecutive numbers. Even at the largest seed, the last possible number
is 900 times 2 to the power of 30 plus 8,191, or 966,367,649,791. Runs
can overlap, so mixing them can produce repeated scans.

The scalar rule divides the box number by 32 and rounds down. Because
32 is two to the fifth power, shifting right five bits gives exactly that
quotient. For a mixed batch, `fast` maps the built-in right shift over
the numbers with a constant shift count. This avoids a Python function
call per scan and needs no table of distinct boxes. It preserves the
order and multiplicity of every scan.

Empty and single-scan batches take a direct path. If both ends of a
longer batch match, the function counts occurrences of the first number.
Only a full match permits computing one code and repeating it. When just
the endpoints match, that test adds a full pass. The checks and iterator
setup can also outweigh the work saved on small batches. Mixed batches
with many duplicates still shift each number. Work is linear in the
batch size. The iterators hold constant state, and building the result
requires space proportional to the number of scans. A different shelf
capacity would require revisiting the shift.

Run `python3 -B -bb check.py` to check known shelf boundaries, both ends
of the input range, overlapping runs, permutations and repeated scans.
