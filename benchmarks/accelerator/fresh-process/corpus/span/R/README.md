# Outbound links by documentation folder

A maintainer can compare a folder’s own pages with its entire subtree to find isolated pages or heavily linked indexes. Each file contributes the number of distinct other Markdown files it links to anywhere in the corpus. Repeated links count once per source. Self-links are excluded. The minimum and maximum describe individual pages. The sum counts directed source and target pairs, so different pages linking to the same destination each contribute.

Folders sort by path components, with direct files in input order before descendants. Each request covers a nonempty direct listing or subtree. Identical ranges merge. The widest ranges come first, breaking ties by starting position. Longer direct listings also supply pages of 32 files in listing order. Only the first 1,024 requests survive.

Run `python3 -IBS -bb check.py` on synthetic records.
