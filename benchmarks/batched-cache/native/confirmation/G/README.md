# Text layout for signs and labels

Run the checks with CPython 3.10 or later and the standard library.

```sh
python3 -B check.py
```

`cases(seed)` returns two `(name, evaluate, batches)` triples. Each batch lists string IDs in display order. Untimed setup builds the synthetic source text, request lists and fixed font table. Each stream has its own seeded generator. Every request has a fresh string object, even when its text repeats. The evaluators perform the layout work when called.

## Departure board

`g-advances` models a board with 28 fictional departures ordered by waiting time, then bay number. Each departure contributes two lists of glyph requests, one for the heading and one for the detail line. Common letters, spaces and digits recur throughout the board.

An ID contains a size code followed by one character. `H` means 21 pixels and `B` means 14 pixels. The result is the horizontal advance in 64ths of a pixel, rounded to the nearest integer with ties up. The synthetic font has 1,024 units per em. It covers ASCII letters, digits, spaces and commas. Each glyph is independent, so the widths omit kerning and contextual shaping.

## Print preview

`g-proofing` lays out 576 invented job labels on 24 sheets of 24 labels each. A reviewer then revisits four sheets, requesting each at its original width and again in a compact format. The first pass has no repeated IDs. The later views reuse some exact requests while changing the width for others.

The ID starts with `W` for 32 columns or `N` for 22, followed by the three-digit job number. The evaluator fits as many whole words as possible on each line and returns the lines joined by newline characters. Text is single-spaced ASCII in a monospaced face. All words fit the narrower column.

Both evaluators return `None` for unsupported IDs. The checks cover seeds 325741 and 918353. They verify glyph rounding with integer division and remainders, compare both label widths with `textwrap.fill`, and replay requests in reverse order.
