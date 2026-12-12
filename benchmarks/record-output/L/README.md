# Search snippets and multilingual titles

`workload.cases(seed)` returns two synthetic streams of complete search index snapshots. Each snapshot is a pair of dictionaries. The first maps a name to a version number. The second maps each current version to its JSON value. Numbers have meaning within one stream only. Generating the data and finding matches are setup work.

## Guide search snippets

`guide-search-snippets` follows 18 edits to a search box. A fictional guide covers 120 stops across 12 neighbourhoods. Typing `mar` finds markets and marinas. At each stop the closest matching destination wins, with passage text breaking ties. The input lists stops by walking time. The JSON export sorts them by name.

Each hit includes a title, a sentence, a highlighted span and walking details. The span uses a zero-based start and an exclusive end in Unicode code points. A null step-free flag means access is unknown. Even when a stop stays visible, the highlight or passage changes with each submitted prefix. Backtracking restores the earlier versions.

## Multilingual café titles

`multilingual-cafe-titles` follows four weeks of daily title exports. Eight languages across 12 neighbourhoods give 96 pages. English, French and Japanese retain one previous route per page, bringing the total to 132 names. Each pair of routes shares a title version. The French paths preserve both composed and decomposed spellings of the accent in `cafés`.

Editors expand four headings each weekday. Weekend exports stay unchanged except on the second weekend, when Friday’s batch is withdrawn for review on Saturday and restored on Sunday.

## Reproduction

Run the checks from this directory with Python 3.10 or later and its standard library.

```sh
python3 -B check.py
```

| Stream | Seed | Snapshots | Names per snapshot | Total JSON bytes | Distinct IDs restored after absence |
| --- | ---: | ---: | ---: | ---: | ---: |
| Snippets | 1 | 18 | 39–90 | 210,282 | 236 |
| Snippets | 2 | 18 | 38–88 | 207,714 | 231 |
| Titles | 1 | 28 | 132 | 274,476 | 8 |
| Titles | 2 | 28 | 132 | 275,350 | 8 |

Byte counts include the first snapshot, every repeat and one line feed per compact ASCII JSON array. The checks compare serialized values whenever an ID returns, verify that snapshots own their mutable containers, rebuild ambiguous searches from full-word matches and check aliases and reversions.

The query history and publication calendar are fixed examples. The seed changes the available walks and editorial order. The streams cover short snippets and title strings. They do not model query execution time, production traffic frequencies or full document indexing.
