# Conditional documentation builds

`workload.cases(seed)` returns two synthetic workflows for a manual with eight chapters of twelve pages each. Each sample is `(initial, count, compute, frames)`. Apply every replacement in a frame before answering its ordered requests. A question may read an input slot or ask a lower-numbered question. Repeated requests keep their positions.

## Editor preview

An author works through one draft per chapter. The browser keeps a three-chapter window open and pins the page being edited. This can request a page twice. Some updates also request the printable articles. Saving a shared tip has no immediate requests. A full public build follows publication of each draft.

The inputs include titles, paragraphs, publication flags, optional tip and related-page selectors, shared tips and a switch for showing drafts. A hidden page returns `None`. Menus and cross-references share links. A link only needs a visible page's title, so two pages can link to one another without recursively rendering their bodies. A public preview can hide a paragraph edit until the draft is published.

Most edits affect a single source. Nearby previews often need the same menu or shared tip. Questions 0–11 render tips, 12–107 render links, 108–115 build chapter menus, 116–211 build printable articles and 212–307 assemble full HTML pages.

## Release matrix

A publisher checks nine revisions for desktop, web and mobile in English, French and Spanish. Each build requests the search record for every page. English builds check issues in one chapter. Both translation reviews check the whole manual. Switching the language or product can change many answers at once.

A product mask decides whether a page is present. Missing translations fall back to English. An empty translated tip deliberately suppresses that tip. Search records combine the title, optional tip and a visible related title, case-folded and encoded as UTF-8 bytes. A hidden page returns `None` for both its record and its issue flags. For visible pages the issue flags add 1 for a missing title translation, 2 for a missing tip translation and 4 for a link to a hidden page.

Questions 0–107 resolve localized resources, 108–203 resolve visible titles, 204–299 build search records and 300–395 report issues. Two translations can render identical text while having different fallback dependencies.

## Reproduction

Run here with Python 3.10 or newer and the standard library.

```sh
python3 -B -bb check.py
```

The checks compare every visited question with a separate build from raw inputs. They verify types, limits, descending calls, path depth and deterministic replay. A visit counts a question once per frame, even when several requests use it.

| Workflow | Seed | Inputs | Questions | Frames | Requests | Visits |
|---|---:|---:|---:|---:|---:|---:|
| editor-preview | 1 | 493 | 308 | 96 | 4,256 | 13,004 |
| editor-preview | 2 | 493 | 308 | 96 | 4,256 | 13,230 |
| release-matrix | 1 | 614 | 396 | 81 | 13,284 | 26,769 |
| release-matrix | 2 | 614 | 396 | 81 | 13,284 | 26,706 |

Both workflows start with structured text in memory. They omit parsing source files, network requests, search ranking and writing a finished site. The deepest observed path contains three calls.
