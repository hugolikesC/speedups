# Two views in a recipe editor

Run the checks with Python 3.10 or later and the standard library.

```sh
python3 -B check.py
```

**Ingredient picker.** For each of 60 ingredient additions, the editor shows
suggestions after the first letter, the family name and the first letter of
the variety. Each list contains up to ten alphabetical matches. A request
such as `beans/black` formats a short label with the usual unit. Many of the
same ingredients remain visible as the search narrows.

**Recipe cards.** An editor reviews 180 grain bowl recipes for print in
editions for two, four and six servings. Each chapter covers one grain and
lists its recipes in title order.
After each edition the editor revisits titles longer than 44 characters,
longest first, to check for wrapping. A request such as `R001/4` scales
five ingredient quantities from the recipe's original serving count and
renders a plain text card. Grams and millilitres round to the nearest whole
unit with ties rounded up. The title limit approximates a layout check.

| Seed | Picker requests | Card requests |
| --- | ---: | ---: |
| 325741 | 845 | 837 |
| 918353 | 869 | 846 |

All records are invented. Untimed setup builds separate read-only indexes,
selects suggestions and orders the chapters and review lists. Each request
gets a fresh string. The views use fixed snapshots and exclude typing,
search, storage and page layout costs. The checker reconstructs the lists
and labels and independently scales the raw quantities with exact fractions.
