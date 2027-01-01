# First answer from a rounded formula

[Plan](PLAN.md) · [Raw times and source hashes](measurements) · [Reader selection](../RESULTS.md) · [Grammar comparison](compare.py)

On 48 ordinary formulas, Speedups 0.29.0 took 2.287× and 2.385× as long as the new reader to check and finish the sum in memory. From process launch with an empty bytecode directory, the ratios were 1.762× and 1.142×. With prepared bytecode they were 1.249× and 1.089×. The new path met the three criteria for use by default. Every one of the 4,320 timed calls and 1,728 timed launches returned the expected integer.

The short reader collects the ten coefficients while reading tokens. It also checks the rounded line, precedence, input size and arithmetic bounds. It can avoid importing the general parser. A formula outside its narrower syntax goes to the original reader. In memory the 24 fallback controls all took longer on both passes. Callers that already have the coefficients can avoid reading formulas entirely.

## Timings

Pass one used CPython 3.13.18 and pass two used 3.15.3 on one Apple Silicon Mac. Rows show mean times across per-formula medians. Call times use microseconds. Launch times use milliseconds. Ratios above one favor the new reader. Ordinary combines established and transfer, excluding the extra-parentheses controls. The first 24 formulas cover 200,000 positions. The 24 transfer examples use shorter inputs between 8 and 256 positions.

| Pass | Cost | Inputs | Original | New | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | call µs | ordinary | 38.556 | 16.859 | 2.287× | 48 / 0 / 0 | 2.006× | 2.527× |
| 1 | call µs | established | 53.261 | 23.849 | 2.233× | 24 / 0 / 0 | 2.006× | 2.471× |
| 1 | call µs | transfer | 23.852 | 9.870 | 2.417× | 24 / 0 / 0 | 2.301× | 2.527× |
| 1 | call µs | fallback | 51.538 | 60.175 | 0.856× | 0 / 0 / 24 | 0.834× | 0.885× |
| 1 | empty ms | ordinary | 90.726 | 51.483 | 1.762× | 48 / 0 / 0 | 1.050× | 2.370× |
| 1 | empty ms | established | 89.656 | 49.490 | 1.812× | 24 / 0 / 0 | 1.494× | 2.370× |
| 1 | empty ms | transfer | 91.797 | 53.475 | 1.717× | 24 / 0 / 0 | 1.050× | 2.317× |
| 1 | empty ms | fallback | 101.579 | 99.056 | 1.025× | 14 / 0 / 10 | 0.891× | 1.184× |
| 1 | prepared ms | ordinary | 41.423 | 33.168 | 1.249× | 47 / 0 / 1 | 0.976× | 1.617× |
| 1 | prepared ms | established | 41.639 | 32.981 | 1.262× | 23 / 0 / 1 | 0.976× | 1.617× |
| 1 | prepared ms | transfer | 41.207 | 33.355 | 1.235× | 24 / 0 / 0 | 1.036× | 1.346× |
| 1 | prepared ms | fallback | 41.872 | 42.310 | 0.990× | 9 / 0 / 15 | 0.906× | 1.184× |
| 2 | call µs | ordinary | 37.149 | 15.574 | 2.385× | 48 / 0 / 0 | 2.096× | 2.664× |
| 2 | call µs | established | 51.214 | 21.920 | 2.336× | 24 / 0 / 0 | 2.096× | 2.664× |
| 2 | call µs | transfer | 23.085 | 9.227 | 2.502× | 24 / 0 / 0 | 2.370× | 2.614× |
| 2 | call µs | fallback | 50.484 | 58.219 | 0.867× | 0 / 0 / 24 | 0.837× | 0.889× |
| 2 | empty ms | ordinary | 47.472 | 41.574 | 1.142× | 47 / 0 / 1 | 0.930× | 1.312× |
| 2 | empty ms | established | 46.775 | 40.319 | 1.160× | 24 / 0 / 0 | 1.013× | 1.312× |
| 2 | empty ms | transfer | 48.169 | 42.830 | 1.125× | 23 / 0 / 1 | 0.930× | 1.302× |
| 2 | empty ms | fallback | 48.661 | 48.761 | 0.998× | 11 / 0 / 13 | 0.891× | 1.234× |
| 2 | prepared ms | ordinary | 33.469 | 30.739 | 1.089× | 46 / 0 / 2 | 0.949× | 1.190× |
| 2 | prepared ms | established | 32.957 | 30.193 | 1.092× | 24 / 0 / 0 | 1.029× | 1.190× |
| 2 | prepared ms | transfer | 33.980 | 31.286 | 1.086× | 22 / 0 / 2 | 0.949× | 1.171× |
| 2 | prepared ms | fallback | 34.124 | 33.982 | 1.004× | 10 / 0 / 14 | 0.892× | 1.374× |

## What was checked

Both paths use the public rounded_query function. All 20,321 differential examples agreed on CPython 3.10 through 3.15. The short path read 7,264 directly. The original parser accepted 124 more and rejected 12,933. Accepted inputs matched all five arguments, including ten coefficients. Rejected inputs matched the exception class. The checks include arithmetic mutations, syntax boundaries, ties and cancellation. They give finite evidence only.

In-process calls start after import. Every measured child started from a new interpreter and read the request on standard input. The clock includes launch through exit and capture of all bytes. Bytecode preparation and installation are outside that interval. The operating system can keep pages and executables in memory. Three launch pairs per input give a noisy view of small changes, especially on fallback controls. These measurements compare the two readers on the same job, with no comparison to a direct loop or an arbitrary program.

## Reproduction

From this directory supply a checkout of the earlier release in ORIGINAL and the release under test in SELECTED. Use Python 3.13 and then 3.15 for the timing passes. Verification uses the stored rows.

```sh
python3 -IBS -bb compare.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3.13 -IBS -bb time_call.py --turn 1 --original "$ORIGINAL" --selected "$SELECTED" --dest "$work/one.jsonl"
python3.15 -IBS -bb time_call.py --turn 2 --original "$ORIGINAL" --selected "$SELECTED" --dest "$work/two.jsonl"
```
