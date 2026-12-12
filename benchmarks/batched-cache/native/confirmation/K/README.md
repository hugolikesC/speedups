# Permalinks and handbook navigation

Run the independent checks with Python 3.10 or newer.

```sh
python3 -B check.py
```

`cases(seed)` builds two synthetic sites using separate local random generators. Setup creates the records, selects the pages and assembles request lists before evaluation. A request carries a fresh string ID. The evaluator receives its records through a read-only mapping and returns a string, or `None` for an unknown ID.

## k-recipe-permalinks

A publisher exports eighteen monthly recipe archives, newest first. Each batch contains one month of posts in reverse publication order. Every post appears exactly once.

Each lookup builds a permalink from the publication month, title and serial number. The title is lowercased and decomposed, combining marks are removed and runs of ASCII letters and digits are joined with hyphens. The serial distinguishes posts with matching titles. The small vocabulary exercises accents and punctuation. This spelling rule would need review for other writing systems.

## k-handbook-links

A gardening handbook is rendered one article at a time in chapter order. The renderer asks for header links, the chapter landing page, the sidebar, previous and next links, then the footer. The current article appears as plain text. Neighbor links recur within a page, chapter links recur nearby and site navigation spans the book.

A lookup wraps a label in a link and escapes its text. All path segments come from a fixed lowercase vocabulary. Styling and placement belong to the surrounding page, so a target gives the same markup wherever it appears. The stream covers link generation only and excludes templates, file access and deployment.

The checks use seeds 325741 and 918353. They reconstruct page order, verify title spelling with explicit letter substitutions and compare every link and permalink in forward and reverse request order.
