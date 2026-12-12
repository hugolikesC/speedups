# Nine answers depended on files that did not exist yet

Across twelve public editions, **nine answers changed solely because a
previously missing file appeared**. Every file that the earlier request
had actually found stayed identical. For example, adding the retrieval
follow-up summary changed the cards for `exact`, `rank` and `search`
without touching the catalog or the original summary.

View | Requests | Changed on revisit | Read a different set of paths | Only missing paths changed
---|---:|---:|---:|---:
`n-edition-outline` | 388 | 9 | 7 | 2
`n-topic-cards` | 120 | 16 | 16 | 7

The last column counts changed answers where the only changes among
previously read paths were additions. The opposite effect also occurs.
In 31 card requests a previously read input changed but the answer stayed
the same.

## Two views of the same edits

* **Article navigation.** Each lab with a README gets a menu for its
  first available article in the order `NEXT.md`, `HYBRID.md`,
  `TRANSFER.md`, `README.md`. The result gives the path, headings and
  one-based source line numbers. This simple dialect uses column-one
  headings of levels one through three and skips fenced code marked by
  three backticks or tildes.
* **Topic cards.** Ten fixed search terms match case-insensitive substrings
  in lab names or catalog descriptions. Each matching lab contributes a
  path and up to 24 words from `TRANSFER_SUMMARY.md`, then `SUMMARY.md`,
  then the description if neither exists. Results follow lab name order.
  Catalog decoding, matching and excerpt selection all run inside the view.

## Source and replay

The span starts immediately after the earlier source study at `7dcd5d35`.
It covers 26 first-parent commits in this repository from
`f34d785521a2c9675adda6ca8a60ce2e87bd1e12` through
`1ac061c03cfde87375e3f89939e8b21a02732208`, inclusive. The first
edition supplies 61 files and an empty initial edit. Eleven later commits
change the selected paths. These are `labs/catalog.json` and the six
filenames above directly under each lab.

[cases.py](cases.py) lists all 97 blob IDs by edition. Only those IDs
go to local Git. Each blob is verified before decoding. The loader builds
deltas and request lists outside evaluation without parsing the articles
or catalog. Both streams are deterministic and ignore the seed.

Run from this directory with Python 3.10+ and a checkout containing the
pinned objects. An explicit repository root is optional.

```sh
python3 -B check.py
python3 -B check.py --repo ../../../..
python3 -B check.py --synthetic
```

The first two commands check every answer against separate implementations,
verify the counts above and compare a digest covering inputs, requests and
outputs. The last runs without Git and includes empty files, withdrawals
and fallback changes. The public editions contain no withdrawals.
