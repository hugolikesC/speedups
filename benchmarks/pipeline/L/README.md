# Multilingual help menu

This synthetic application previews the navigation menu of a help centre. Each of eight sections has ten articles. The editor can switch languages, change a translation, include drafts, search and preview the public menu. A client receives all 88 slots after each edit. A JSON null clears a hidden article or an empty section.

## What changes

The session starts in English. An editor then reviews the sections in a seeded order, alternating between French and Japanese. Each visit includes a live title replacement, publication, a search with backspacing, a public preview and a batch of nine reviewed translations. A trailing space can change the underlying text without changing the menu. A language or search change can affect every section.

| Seed | Unchanged | 1–2 rows changed | 3–24 rows changed | 25 or more changed |
| --- | ---: | ---: | ---: | ---: |
| 1 | 17 | 49 | 16 | 30 |
| 2 | 19 | 45 | 16 | 32 |

These counts compare the 112 consecutive pairs of answers. The first answer also requires a full JSON document.

## Menu rules

- The language selects an English, French or Japanese title. Outer whitespace is trimmed. An empty or missing translation falls back to the required English text. Article labels show an `[EN]` tag on fallback.
- Search matches a substring of the displayed title after Unicode NFKC normalization and case folding. This makes decomposed accents and full-width forms searchable while preserving the displayed spelling. Badges are excluded from search.
- The active article starts with `›`. A pencil marks drafts, visible only to editors. A star marks revisions aged zero through six days.
- A nonempty section shows its localized heading and visible count. Fixed keys use the original French section slug and, for articles, an English action slug. Sorting uses the raw keys before ASCII JSON escaping.

## Implementation and verification

`app.case(seed)` returns 429 input fields, 585 calculation nodes, 88 target indices, their names and 113 frames. Recomputing the entire graph at each frame calls 66,105 nodes. The first five fields select language, search text, editor mode, active article and current day. Each section then provides three localized headings and ten records with three titles, a draft flag and revision day.

`app.direct(initial, names)` precomputes the fixed record positions and name order and configures a standard JSON encoder. Each call to `apply(edits)` rebuilds the menu in one scan. It skips hidden drafts early and avoids search normalization of article titles for an empty query. One encoder call emits the whole array, followed by a single LF byte.

Run the checks with Python 3.10 or later and its standard library.

```sh
python3 -B -bb check.py
```

The checker traverses the graph, compares exact bytes against the direct implementation on both seeds, and exercises a separate example with a quoted title, an emoji, a decomposed query, fallback text and the seven-day boundary.

The menu has a fixed set of routes. The session models title editing and filtering without inserting articles, reordering navigation or searching article bodies. The counts describe this generated history and make no timing claim.
