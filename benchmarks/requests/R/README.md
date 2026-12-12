# Conditional data quality checks

`workload.cases(seed)` builds two synthetic streams using a private random generator. Each value in the returned dictionary is `(initial, count, compute, frames)`. Start with the tuple of input fields, apply each edit dictionary, then answer the requested question numbers in order, including duplicates. An empty request tuple still commits edits. `compute(q, read, ask)` can read a field or ask a lower numbered question. Its result is a string, an integer or `None`.

## Member delivery checks

`member-delivery-checks` models a directory of 80 members sharing 48 households. Its 512 fields feed 848 possible questions over 120 frames. Staff edit one field at a time. A rotating 16-member page shows the chosen route, first issue and delivery preview. A refresh also requests issues across the directory, overlapping the page. A detail view asks for one inbox check. Some saves have no open view.

Each household has a street, optional unit, town and five-digit postal code. Members follow with a household index, name, preference and inbox each. Six questions per household clean the fields, check them in priority order and format a label. The seven questions per member follow all household questions. They provide a cleaned name, preference and inbox, an inbox check, the selected route, the blocking issue and a preview. For example, question 294 renders the first member's preview and can depend on a different household after a move.

A missing preference defaults to automatic delivery. Automatic delivery uses email if it passes a simple local format check and falls back to post. Explicit preferences do not fall back. Postal delivery looks up the current household by index. A hold stops the check early. Names and street fields collapse whitespace. Email addresses preserve local-part case and fold the domain to lowercase. These rules check record shape only. They do not establish deliverability.

## Listing import checks

`listing-import-checks` models 96 successive pages of an art print catalogue. Each page reuses the same 48 row positions for new listings. Only changed fields are sent. The importer asks for the first error on every row, then requests a preview, effective price and delivery check on a varying window of rows.

The 384 inputs hold blocks of eight fields in the order stock code, title, delivery mode, regular price, optional offer, quantity, weight and file reference. Each row has twelve questions, for 576 in total. Six normalize the first five fields and the file reference. The rest check identity, check prices, select a price, check supply, prioritize errors and render a valid card.

Prices use one to six ASCII digits, a point and two digits. Parsing gives integer cents, `None` for blanks and `-1` for invalid syntax. Prices must be positive and an offer must beat the regular price. Download listings need a file reference. Physical listings need nonnegative stock. A parcel needs positive weight only when stock is available. A pickup never consults weight. A status can stay unchanged even when the fields behind it change.

## Check the streams

Run `python3 -B check.py` with Python 3.10 or newer. Independent eager record rules check every question in every frame. A separate recursive traversal records only the closure of the actual requests before checking dormant questions. It also validates types, bounds, ordering, depth and reproducibility.

| Stream | Seed | Requests | Reached | Same inputs on revisits | Changed call sequences |
| --- | ---: | ---: | ---: | ---: | ---: |
| Directory | 1 | 7,955 | 26,370 | 25,441 / 25,662 | 70 |
| Directory | 2 | 7,955 | 25,429 | 24,490 / 24,722 | 63 |
| Import | 1 | 9,753 | 43,025 | 1,641 / 42,449 | 7,572 |
| Import | 2 | 9,738 | 43,071 | 1,600 / 42,495 | 7,351 |

Reached counts distinct frame and question pairs. A revisit compares a question with its previous demanded evaluation, including across skipped frames. Same inputs means that every transitively read slot and value matched. Changed sequences count differences in the ordered direct reads and child calls. These observations show how often the input evidence stays stable. They measure neither execution time nor the hit rate of a particular cache.
