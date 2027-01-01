# When the right text is in the wrong place

All 24 readers found the intended function on a simple trial. That result hid a problem. In a separate set of [282 examples](cases), 123 had no top-level function of the requested name at the supplied line. A method inside a class, a function inside a condition or a worked example inside a long string can have the right name. Across those 123 negative cases, 13 of the 24 readers returned at least one plausible but misplaced definition. That excludes those 13 implementations from direct adoption, regardless of speed. No candidate reader in this comparison is installed as a wrapper.

The [driver](excerpts.py) parses the complete module, finds the expected top-level function and compares its syntax with each proposed excerpt. No sample module is run. The 159 positive cases include indentation changes, comments, line endings, nested blocks, multiline headers, strings and repeated names. A decline is a permissible request for the original parser. Among candidates with zero misplaced definitions here, AM recovered the most targets, 151 of 159. That is evidence on these samples only. A real wrapper must still check the loaded code and the arguments.

| Candidate | Exact | Declined a target | Correctly declined absence | Misplaced | Different tree | Wrong name | Invalid or raised |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](candidates/D/reader.py) | 144 | 15 | 123 | 0 | 0 | 0 | 0 |
| [G](candidates/G/reader.py) | 132 | 27 | 123 | 0 | 0 | 0 | 0 |
| [R](candidates/R/reader.py) | 138 | 21 | 97 | 26 | 0 | 0 | 0 |
| [V](candidates/V/reader.py) | 144 | 15 | 123 | 0 | 0 | 0 | 0 |
| [AA](candidates/AA/reader.py) | 141 | 18 | 122 | 1 | 0 | 0 | 0 |
| [AE](candidates/AE/reader.py) | 151 | 8 | 95 | 28 | 0 | 0 | 0 |
| [AM](candidates/AM/reader.py) | 151 | 8 | 123 | 0 | 0 | 0 | 0 |
| [AN](candidates/AN/reader.py) | 139 | 20 | 122 | 1 | 0 | 0 | 0 |
| [AS](candidates/AS/reader.py) | 137 | 22 | 123 | 0 | 0 | 0 | 0 |
| [AY](candidates/AY/reader.py) | 144 | 15 | 123 | 0 | 0 | 0 | 0 |
| [BD](candidates/BD/reader.py) | 144 | 15 | 122 | 1 | 0 | 0 | 0 |
| [BH](candidates/BH/reader.py) | 151 | 8 | 95 | 28 | 0 | 0 | 0 |
| [BJ](candidates/BJ/reader.py) | 146 | 13 | 123 | 0 | 0 | 0 | 0 |
| [BO](candidates/BO/reader.py) | 146 | 13 | 123 | 0 | 0 | 0 | 0 |
| [BP](candidates/BP/reader.py) | 141 | 18 | 122 | 1 | 0 | 0 | 0 |
| [BQ](candidates/BQ/reader.py) | 149 | 10 | 123 | 0 | 0 | 0 | 0 |
| [BT](candidates/BT/reader.py) | 141 | 18 | 122 | 1 | 0 | 0 | 0 |
| [BU](candidates/BU/reader.py) | 144 | 15 | 123 | 0 | 0 | 0 | 0 |
| [BW](candidates/BW/reader.py) | 151 | 8 | 95 | 28 | 0 | 0 | 0 |
| [BY](candidates/BY/reader.py) | 133 | 26 | 122 | 1 | 0 | 0 | 0 |
| [CI](candidates/CI/reader.py) | 146 | 13 | 96 | 27 | 0 | 0 | 0 |
| [CJ](candidates/CJ/reader.py) | 101 | 58 | 123 | 0 | 0 | 0 | 0 |
| [CO](candidates/CO/reader.py) | 138 | 21 | 97 | 26 | 0 | 0 | 0 |
| [CR](candidates/CR/reader.py) | 151 | 8 | 95 | 28 | 0 | 0 | 0 |

Run `python3 -IBS -bb benchmarks/accelerator/ordinary-loops/modules/excerpts.py` from the repository root to regenerate the counts. The numeric columns appear in the order above. CPython 3.10, 3.13 and 3.15 produced identical counts. This source-location challenge is separate from the [timing protocol](PLAN.md).
