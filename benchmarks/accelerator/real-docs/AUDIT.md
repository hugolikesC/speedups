# Markdown link and heading audit

The [pinned corpus](corpus.json) contains 2,983 Markdown files (15,402,531 UTF-8 bytes), 11,339 headings and 1,432 fenced examples. The [plan](PLAN.md) defines the grammar and exclusions.

| Inline matches | Count |
| --- | --- |
| External or absolute | 95 |
| Other destinations | 4,210 |
| Explicit Markdown files | 4,018 |
| Directory links | 307 |
| Same-page fragments | 1 |

Of 8,631 matched inline links, 4,326 qualify for local lookup. 102 have no tracked Markdown target. 4 resolved pages have empty heading lists and stay in both tasks.

| Task | Records | Distinct records | Sources | Literals | Source-target pairs | Targets | Bytes over occurrences | Returned headings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All | 4,224 | 4,224 | 553 | 1,943 | 3,549 | 1,633 | 27,667,939 | 18,036 |
| Unique | 1,633 | 1,633 | 246 | 1,122 | 1,633 | 1,633 | 10,096,132 | 6,732 |

Each distinct target contributes its complete text size once per occurrence in the bytes column. This describes the input to direct scanning. The [registration](registration.json) retains every candidate span, normalized path and the ordered-answer digests.

## Excluded directories

These directory links lack a tracked README.md at the resolved path. A directory can still be a valid destination. Positions count Unicode characters from zero and exclude the end.

| Source | Links without a Markdown index |
| --- | --- |
| `benchmarks/accelerator/first-bundled/README.md` | 1 |
| `benchmarks/accelerator/locality/README.md` | 1 |
| `benchmarks/general/replication/RESULTS.md` | 100 |

| Source | Ordinal | Start | End | Literal destination |
| --- | --- | --- | --- | --- |
| `benchmarks/accelerator/first-bundled/README.md` | 4 | 1061 | 1108 | `../first-maps/entries/` |
| `benchmarks/accelerator/locality/README.md` | 4 | 132 | 163 | `features/` |
| `benchmarks/general/replication/RESULTS.md` | 3 | 3456 | 3488 | `../challenge/Y/` |
| `benchmarks/general/replication/RESULTS.md` | 6 | 3619 | 3654 | `../challenge/BY/` |
| `benchmarks/general/replication/RESULTS.md` | 9 | 3786 | 3821 | `../challenge/G/` |
| `benchmarks/general/replication/RESULTS.md` | 12 | 3956 | 3992 | `../challenge/BE/` |
| `benchmarks/general/replication/RESULTS.md` | 15 | 4126 | 4160 | `../challenge/I/` |
| `benchmarks/general/replication/RESULTS.md` | 18 | 4295 | 4331 | `../challenge/BD/` |
| `benchmarks/general/replication/RESULTS.md` | 21 | 4469 | 4503 | `../challenge/AR/` |
| `benchmarks/general/replication/RESULTS.md` | 24 | 4637 | 4671 | `../challenge/BB/` |
| `benchmarks/general/replication/RESULTS.md` | 27 | 4805 | 4839 | `../challenge/CU/` |
| `benchmarks/general/replication/RESULTS.md` | 30 | 4975 | 5013 | `../challenge/BX/` |
| `benchmarks/general/replication/RESULTS.md` | 33 | 5148 | 5181 | `../challenge/L/` |
| `benchmarks/general/replication/RESULTS.md` | 36 | 5318 | 5354 | `../challenge/AK/` |
| `benchmarks/general/replication/RESULTS.md` | 39 | 5492 | 5528 | `../challenge/BC/` |
| `benchmarks/general/replication/RESULTS.md` | 42 | 5664 | 5699 | `../challenge/W/` |
| `benchmarks/general/replication/RESULTS.md` | 45 | 5835 | 5871 | `../challenge/BN/` |
| `benchmarks/general/replication/RESULTS.md` | 48 | 6005 | 6039 | `../challenge/BR/` |
| `benchmarks/general/replication/RESULTS.md` | 51 | 6178 | 6216 | `../challenge/BO/` |
| `benchmarks/general/replication/RESULTS.md` | 54 | 6351 | 6388 | `../challenge/B/` |
| `benchmarks/general/replication/RESULTS.md` | 57 | 6524 | 6560 | `../challenge/BV/` |
| `benchmarks/general/replication/RESULTS.md` | 60 | 6692 | 6727 | `../challenge/F/` |
| `benchmarks/general/replication/RESULTS.md` | 63 | 6862 | 6897 | `../challenge/CA/` |
| `benchmarks/general/replication/RESULTS.md` | 66 | 7034 | 7069 | `../challenge/AX/` |
| `benchmarks/general/replication/RESULTS.md` | 69 | 7204 | 7240 | `../challenge/AD/` |
| `benchmarks/general/replication/RESULTS.md` | 72 | 7379 | 7417 | `../challenge/AU/` |
| `benchmarks/general/replication/RESULTS.md` | 75 | 7554 | 7589 | `../challenge/BH/` |
| `benchmarks/general/replication/RESULTS.md` | 78 | 7727 | 7761 | `../challenge/AS/` |
| `benchmarks/general/replication/RESULTS.md` | 81 | 7901 | 7939 | `../challenge/CM/` |
| `benchmarks/general/replication/RESULTS.md` | 84 | 8073 | 8106 | `../challenge/K/` |
| `benchmarks/general/replication/RESULTS.md` | 87 | 8240 | 8278 | `../challenge/AV/` |
| `benchmarks/general/replication/RESULTS.md` | 90 | 8417 | 8451 | `../challenge/AC/` |
| `benchmarks/general/replication/RESULTS.md` | 93 | 8589 | 8625 | `../challenge/CC/` |
| `benchmarks/general/replication/RESULTS.md` | 96 | 8762 | 8800 | `../challenge/AL/` |
| `benchmarks/general/replication/RESULTS.md` | 99 | 8939 | 8973 | `../challenge/CD/` |
| `benchmarks/general/replication/RESULTS.md` | 102 | 9111 | 9145 | `../challenge/BT/` |
| `benchmarks/general/replication/RESULTS.md` | 105 | 9281 | 9317 | `../challenge/CG/` |
| `benchmarks/general/replication/RESULTS.md` | 108 | 9454 | 9490 | `../challenge/AG/` |
| `benchmarks/general/replication/RESULTS.md` | 111 | 9627 | 9662 | `../challenge/BW/` |
| `benchmarks/general/replication/RESULTS.md` | 114 | 9800 | 9836 | `../challenge/AY/` |
| `benchmarks/general/replication/RESULTS.md` | 117 | 9970 | 10003 | `../challenge/Z/` |
| `benchmarks/general/replication/RESULTS.md` | 120 | 10137 | 10173 | `../challenge/BL/` |
| `benchmarks/general/replication/RESULTS.md` | 123 | 10309 | 10344 | `../challenge/BM/` |
| `benchmarks/general/replication/RESULTS.md` | 126 | 10481 | 10517 | `../challenge/AN/` |
| `benchmarks/general/replication/RESULTS.md` | 129 | 10651 | 10685 | `../challenge/BS/` |
| `benchmarks/general/replication/RESULTS.md` | 132 | 10820 | 10855 | `../challenge/E/` |
| `benchmarks/general/replication/RESULTS.md` | 135 | 10991 | 11024 | `../challenge/Q/` |
| `benchmarks/general/replication/RESULTS.md` | 138 | 11157 | 11190 | `../challenge/H/` |
| `benchmarks/general/replication/RESULTS.md` | 141 | 11323 | 11358 | `../challenge/R/` |
| `benchmarks/general/replication/RESULTS.md` | 144 | 11497 | 11532 | `../challenge/CL/` |
| `benchmarks/general/replication/RESULTS.md` | 147 | 11669 | 11702 | `../challenge/CI/` |
| `benchmarks/general/replication/RESULTS.md` | 150 | 11838 | 11874 | `../challenge/U/` |
| `benchmarks/general/replication/RESULTS.md` | 153 | 12009 | 12044 | `../challenge/T/` |
| `benchmarks/general/replication/RESULTS.md` | 156 | 12178 | 12214 | `../challenge/C/` |
| `benchmarks/general/replication/RESULTS.md` | 159 | 12351 | 12387 | `../challenge/AB/` |
| `benchmarks/general/replication/RESULTS.md` | 162 | 12521 | 12558 | `../challenge/M/` |
| `benchmarks/general/replication/RESULTS.md` | 165 | 12696 | 12732 | `../challenge/CB/` |
| `benchmarks/general/replication/RESULTS.md` | 168 | 12871 | 12908 | `../challenge/CR/` |
| `benchmarks/general/replication/RESULTS.md` | 171 | 13043 | 13076 | `../challenge/S/` |
| `benchmarks/general/replication/RESULTS.md` | 174 | 13211 | 13249 | `../challenge/BP/` |
| `benchmarks/general/replication/RESULTS.md` | 177 | 13388 | 13422 | `../challenge/BJ/` |
| `benchmarks/general/replication/RESULTS.md` | 180 | 13559 | 13595 | `../challenge/AW/` |
| `benchmarks/general/replication/RESULTS.md` | 183 | 13731 | 13766 | `../challenge/N/` |
| `benchmarks/general/replication/RESULTS.md` | 186 | 13904 | 13940 | `../challenge/BK/` |
| `benchmarks/general/replication/RESULTS.md` | 189 | 14079 | 14115 | `../challenge/CJ/` |
| `benchmarks/general/replication/RESULTS.md` | 192 | 14253 | 14289 | `../challenge/AF/` |
| `benchmarks/general/replication/RESULTS.md` | 195 | 14428 | 14466 | `../challenge/AO/` |
| `benchmarks/general/replication/RESULTS.md` | 198 | 14604 | 14642 | `../challenge/CP/` |
| `benchmarks/general/replication/RESULTS.md` | 201 | 14782 | 14818 | `../challenge/CN/` |
| `benchmarks/general/replication/RESULTS.md` | 204 | 14957 | 14995 | `../challenge/BF/` |
| `benchmarks/general/replication/RESULTS.md` | 207 | 15133 | 15169 | `../challenge/AH/` |
| `benchmarks/general/replication/RESULTS.md` | 210 | 15305 | 15340 | `../challenge/X/` |
| `benchmarks/general/replication/RESULTS.md` | 213 | 15473 | 15506 | `../challenge/D/` |
| `benchmarks/general/replication/RESULTS.md` | 216 | 15643 | 15679 | `../challenge/AZ/` |
| `benchmarks/general/replication/RESULTS.md` | 219 | 15817 | 15855 | `../challenge/CO/` |
| `benchmarks/general/replication/RESULTS.md` | 222 | 15993 | 16029 | `../challenge/CE/` |
| `benchmarks/general/replication/RESULTS.md` | 225 | 16168 | 16203 | `../challenge/BU/` |
| `benchmarks/general/replication/RESULTS.md` | 228 | 16336 | 16369 | `../challenge/P/` |
| `benchmarks/general/replication/RESULTS.md` | 231 | 16505 | 16542 | `../challenge/CK/` |
| `benchmarks/general/replication/RESULTS.md` | 234 | 16679 | 16715 | `../challenge/AA/` |
| `benchmarks/general/replication/RESULTS.md` | 237 | 16852 | 16886 | `../challenge/AE/` |
| `benchmarks/general/replication/RESULTS.md` | 240 | 17023 | 17060 | `../challenge/A/` |
| `benchmarks/general/replication/RESULTS.md` | 243 | 17196 | 17230 | `../challenge/CF/` |
| `benchmarks/general/replication/RESULTS.md` | 246 | 17365 | 17402 | `../challenge/O/` |
| `benchmarks/general/replication/RESULTS.md` | 249 | 17539 | 17573 | `../challenge/CQ/` |
| `benchmarks/general/replication/RESULTS.md` | 252 | 17710 | 17746 | `../challenge/BZ/` |
| `benchmarks/general/replication/RESULTS.md` | 255 | 17881 | 17918 | `../challenge/J/` |
| `benchmarks/general/replication/RESULTS.md` | 258 | 18054 | 18090 | `../challenge/BI/` |
| `benchmarks/general/replication/RESULTS.md` | 261 | 18225 | 18263 | `../challenge/AT/` |
| `benchmarks/general/replication/RESULTS.md` | 264 | 18400 | 18437 | `../challenge/CT/` |
| `benchmarks/general/replication/RESULTS.md` | 267 | 18574 | 18608 | `../challenge/CS/` |
| `benchmarks/general/replication/RESULTS.md` | 270 | 18743 | 18779 | `../challenge/AM/` |
| `benchmarks/general/replication/RESULTS.md` | 273 | 18918 | 18952 | `../challenge/BG/` |
| `benchmarks/general/replication/RESULTS.md` | 276 | 19089 | 19127 | `../challenge/AJ/` |
| `benchmarks/general/replication/RESULTS.md` | 279 | 19264 | 19299 | `../challenge/CH/` |
| `benchmarks/general/replication/RESULTS.md` | 282 | 19438 | 19476 | `../challenge/BQ/` |
| `benchmarks/general/replication/RESULTS.md` | 285 | 19612 | 19646 | `../challenge/AI/` |
| `benchmarks/general/replication/RESULTS.md` | 288 | 19783 | 19819 | `../challenge/AQ/` |
| `benchmarks/general/replication/RESULTS.md` | 291 | 19961 | 19997 | `../challenge/BA/` |
| `benchmarks/general/replication/RESULTS.md` | 294 | 20136 | 20170 | `../challenge/AP/` |
| `benchmarks/general/replication/RESULTS.md` | 297 | 20306 | 20341 | `../challenge/V/` |
| `benchmarks/general/replication/RESULTS.md` | 299 | 20540 | 20562 | `../programs/` |
