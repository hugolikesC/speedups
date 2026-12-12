# Plural labels and illustrated glossary cards

Run the independent checks from this directory with Python 3.10 or later and the standard library.

```sh
python3 -B check.py
```

`cases.py` supplies two invented editorial applications. For each, `cases(seed)` yields a name, a function from a string ID to an answer, and a list of pages. The vocabulary, short definitions and editorial notes are fixed source material. Setup uses separate seeded random streams to build all page requests before evaluation. Each occurrence gets a newly constructed string. Neither function retains previous answers.

## j-item-plurals

A catalogue editor proofreads one page per colour. Each page lists a selection of available items in alphabetical order. A singular label such as `blue trophy` requests its plural, `blue trophies`. Each label appears once. The editor needs only a small set of spelling rules and three irregular forms. This vocabulary covers the catalogue and omits the wider exceptions of English.

## j-gloss-cards

An illustrated craft glossary pairs twelve motifs with eight forms. Each of twelve chapters introduces a motif over five pages. Some illustrations revisit the previous two chapters. Every illustration requests a glossary card followed by its comparison card. Terms recur within pages and across the chapter.

A card combines a definition, a usage note and a cross-reference. For example, `fern tile` gives

```text
fern tile (noun)
A square inlay with paired leaves on
a slender stem. Align the pattern
with the tile edges.
Compare fern disc.
```

The body fits whole words into 36 columns. The vocabulary uses plain ASCII and assumes a fixed-width display. Both applications return `None` for an unknown term.

The checks cover seeds `325741` and `918353`. They verify page order, linked terms and answers in both traversal directions. They also check every supported term against a separate spelling table or a card built with `textwrap.fill`.
