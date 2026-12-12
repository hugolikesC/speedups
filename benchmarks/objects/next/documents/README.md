# Public Markdown exports

These records model four ways a documentation service might export real project text. They come from 49 distinct files in this repository, each assigned to a single export. Files are read once in the order of `documents.PINS`. The records preserve markup, punctuation and Unicode. Metadata such as source path travels with each record so a consumer can identify it independently.

| Stream | Files | Records | UTF-8 bytes | Smallest / median / largest record in bytes |
| --- | ---: | ---: | ---: | ---: |
| `documents-pages` | 29 | 29 | 125,145 | 2,657 / 4,174 / 7,113 |
| `documents-passages` | 9 | 179 | 185,665 | 157 / 1,058 / 1,120 |
| `documents-lines` | 7 | 1,496 | 276,427 | 89 / 179 / 481 |
| `documents-tables` | 4 | 1,852 | 667,890 | 179 / 368 / 427 |

The byte counts use compact JSON in insertion order, without ASCII substitution or a record delimiter. The streams deliberately differ in useful work. For example, a single record can contain an entire page or a single line in a search index.

- **Pages** contain the repository-relative path, title from the first heading, raw byte count, line count and entire Markdown file including line endings.
- **Passages** pack consecutive whole lines into a body of at most 1,024 UTF-8 bytes. The first and last line numbers are inclusive. Concatenating a file's bodies restores all of its original bytes in order.
- **Lines** carry the source path, original line number and nonblank text, omitting only the line ending of each selected line.
- **Tables** produce one record per data row with the path, table number, row number and column labels in source order. The parser accepts the reviewed reports' rectangular pipe tables. It strips boundary whitespace from cells, leaves numbers and inline markup in their source spelling and appends ` (2)`, ` (3)` and so on to repeated headings. It rejects column collisions. This limited parser assumes no escaped pipes or multiline cells.

All positions start at one. There is no duplication to meet a record count. The exports come from technical writing in one project and do not represent arbitrary website content or the full range of legal JSON values.

## Reproduce offline

Use Python 3.10 or later and a trusted local source tree with the selected files in their original UTF-8 form. From this directory run

```sh
python3 -I -B -S -bb check.py
```

For a separate source archive, pass `--checkout PATH` pointing to its root. The files must match the SHA-256 allowlist exactly, including line endings. A missing, symlinked or changed source fails the build. No network or Git commands are needed.

`documents.cases()` uses the containing repository. `documents.build(root)` accepts a separate source root. Both return fresh ordered dictionaries mapping stream names to lists of flat dictionaries of strings and signed integers. Source reading, parsing and integrity checks belong to input preparation and should be kept outside writer measurements.

The checker independently reconstructs page metadata, contiguous spans, nonblank line numbers and table rows. It also checks each field type, JSON round trip, the order of keys, the 100 KiB to 2 MiB stream budget and rejection of a bad source digest. Each printed line gives the stream name, record count, total bytes and SHA-256 over successive compact UTF-8 JSON records, each prefixed for hashing by its eight-byte big-endian length. The length prefixes do not count towards the totals.
