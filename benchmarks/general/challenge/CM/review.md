# Repeated byte streams with ordered output

The submitted cycle shortcut transfers to chunk processors whose entire
future behavior is determined by a small control state. It is most useful
when both the bytes and that state recur quickly. **Short input periods
alone are insufficient.** A constant odd shade restores an 8-bit carry
after 256 pixels, or 32 eight-pixel steps. That exceeds the submitted
16-step probe. Noise also fragments runs, and all output bytes still have
to reach the caller.

The challenger first factors the input into verified word repetitions and
literal spans. A repeated 64-byte prefix suggests a period of at most 32.
Whole-word comparisons establish the extent. Missed runs remain literal.
The three consumers use different properties.

- A relay repeats its edges and tick increment once a word leaves its
  entering state unchanged. The level transition is monotone on six levels.
- Carton packing records open fills at word boundaries and repeats the
  closed-fill subsequence on a return. Conservation of weight gives waste.
- A raster word of brightness sum S restores the carry after
  `256 // gcd(S, 256)` words. Generate at most one cycle, then repeat and
  truncate. For irregular pixels, pack shades as base B = 2²⁴ digits
  with carry added to the first. For packed integer X,
  `X + X // (B - 1)` holds inclusive prefix sums. The geometric series
  adds successively shifted copies of X. The digit sum is at most
  16,711,680 per chunk, below B − 1, so neither the digits nor the
  fractional tail overflow. Differencing successive prefix totals divided
  by 256 and rounded down yields the ordered dot bytes.

The arithmetic path spends temporary memory widening each pixel to three
bytes and performing integer operations. Long motifs, short noisy batches
and output copying can erase any benefit. The submitted method needs less
application-specific reasoning. These are workload-dependent alternatives.

Run `python3 -B check.py /path/to/trial.py` with the reviewed module.
The checks compare full replies and nested types on both seeds, cycle
boundaries, irregular separators, all constant shades and chunk boundaries.
