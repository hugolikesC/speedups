# Catalogue line preview

An editor scrolls through 72 text blocks in a print catalogue, revises captions and tests six shared styles. Each viewport asks for the height, overflow and four possible lines of 12 blocks. The selection inspector also asks for its effective width, natural line count, full preview and height. That last request deliberately repeats a measurement used by the viewport.

The final section contains short footnotes. Its overflow marker changes while all the text fits. A longer note activates the marker later. Other edits change the marker between views, double the scale under a local width override, remove the override and switch styles away and back.

## Layout rules

This is a fixed-pitch proof. One Unicode code point occupies one cell after whitespace folding and optional uppercasing. The model does not shape glyphs, measure grapheme clusters or handle bidirectional layout.

The canvas is 24–96 units wide. A style gets the larger of 12 cells and the integer quotient of the width remaining after both insets divided by scale. A local override replaces this measure and can exceed the canvas. Words wrap greedily. A word wider than a line breaks at the cell boundary. Empty text occupies one blank line.

When a style hides lines, the last visible line makes room for a marker, keeping whole words where possible. Alignment adds leading spaces only. Centering rounds the left padding down. Height equals the visible line count times scale.

## Interface

`workload.cases(seed)` returns one sample called `catalogue-line-preview`. Its 253 inputs use zero-based indices.

- Input 0 holds the canvas width.
- Each style starts at `1 + 6*s`. Its fields are inset (0–8), scale (1 or 2), uppercase (0 or 1), alignment (`left`, `center` or `right`), line limit (1–4) and marker (up to eight characters without LF).
- Each block starts at `37 + 3*b`. Its fields are text (up to 256 characters), style ID (0–5) and a width override (12–96 or `None`).

Questions 0–5 return style measures. Each block then has 11 questions starting at `6 + 11*b`. In order they return the normalized text, effective width, wrapped text, natural line count, hidden line count, preview, height and four individual lines. Multiline strings use LF. Missing lines return `None`.

## Direct implementation

`special(initial, count, compute)` indexes the inputs directly. It tracks which blocks use each style, which inherit their measure and which are clipped. A style marker can only affect previously clipped blocks or blocks already due for layout. A scale change can affect height even when width is overridden.

Each call applies all edits, including those on empty pages. The implementation refreshes stale requested blocks once each. It reuses line breaks when source text, uppercase mode and effective width agree. An ordered gather returns all requested scalars, including duplicates. Storage is bounded by the document size. An isolated request for a single field can pay for laying out the whole block.

## Verification

Use Python 3.10 or later and the standard library.

```sh
python3 -B -bb check.py
```

Both seeds have 798 possible questions, 102 frames and 7,449 individual requests. A fresh recursive memo reaches 13,340 question and frame pairs per seed, with maximum depth seven. The checks compare exact result types and values, exercise hand-calculated layouts, shuffle changes to shared and local settings, and visit every question in arbitrary order.
