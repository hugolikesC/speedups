# Bounded readers on whole input documents

[Controller](../cmd/readers/main.go) · [Examples](cases.py) · [First pass](measurements/read-1.jsonl) · [Second pass](measurements/read-2.jsonl)

The two passes used 192 documents. Each family has 48 valid documents and 48 invalid ones. Each method processed valid cases in five shuffled blocks. The second pass reversed the order of jobs and methods. Invalid cases ran once per method per pass and do not enter the rankings. All 12,480 valid reads and 2,496 rejections matched, including table order and signed values.

Each trial starts with an input byte slice in memory. The existing command accepts a reader and pays for an internal copy. The candidates take the bytes directly. This comparison includes the cost of those different interfaces. It excludes opening a file, process startup, computing the requested answer and result checks. A shorter read does not imply the same improvement in a whole command.

For each method, sum its 48 job medians. Divide the original total by the candidate total. A ratio above one favors the candidate. Ranking uses the first pass. Short includes documents no larger than 256 bytes. These are development measurements on one Apple Silicon machine and do not change any shipped command.

## Repeating updates

Each pass includes 25 short documents.

| Method | First ms | First ratio | Wins | Second ms | Second ratio | Wins | Short wins first | Short wins second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [AY](step/AY/README.md) | 1.3593 | 7.947× | 48 | 1.3385 | 8.199× | 48 | 25 | 25 |
| [D](step/D/README.md) | 1.4186 | 7.614× | 48 | 1.4788 | 7.421× | 48 | 25 | 25 |
| [AE](step/AE/README.md) | 1.4278 | 7.565× | 48 | 1.4213 | 7.721× | 48 | 25 | 25 |
| [AM](step/AM/README.md) | 1.4458 | 7.471× | 48 | 1.4517 | 7.560× | 48 | 25 | 25 |
| [R](step/R/README.md) | 1.4985 | 7.208× | 48 | 1.5020 | 7.306× | 48 | 25 | 25 |
| [G](step/G/README.md) | 1.5850 | 6.815× | 48 | 1.5780 | 6.955× | 48 | 25 | 25 |
| [AS](step/AS/README.md) | 1.6020 | 6.742× | 48 | 1.6194 | 6.777× | 48 | 25 | 25 |
| [V](step/V/README.md) | 1.6933 | 6.379× | 48 | 1.6965 | 6.469× | 48 | 25 | 25 |
| [AA](step/AA/README.md) | 1.7764 | 6.080× | 48 | 1.7278 | 6.352× | 48 | 25 | 25 |
| [BH](step/BH/README.md) | 1.9553 | 5.524× | 48 | 1.9567 | 5.609× | 48 | 25 | 25 |
| [AN](step/AN/README.md) | 1.9636 | 5.501× | 48 | 1.9461 | 5.639× | 48 | 25 | 25 |
| [BD](step/BD/README.md) | 1.9640 | 5.500× | 48 | 1.9917 | 5.510× | 48 | 25 | 25 |
| Original | 10.8013 | 1.000× | 0 | 10.9745 | 1.000× | 0 | 0 | 0 |
## Integer tables

Each pass includes 29 short documents.

| Method | First ms | First ratio | Wins | Second ms | Second ratio | Wins | Short wins first | Short wins second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](sum/D/README.md) | 5.7080 | 2.438× | 48 | 5.6774 | 2.489× | 48 | 29 | 29 |
| [BD](sum/BD/README.md) | 5.9991 | 2.320× | 48 | 6.0207 | 2.347× | 48 | 29 | 29 |
| [AN](sum/AN/README.md) | 6.6083 | 2.106× | 48 | 6.6281 | 2.132× | 48 | 29 | 29 |
| [AE](sum/AE/README.md) | 6.7354 | 2.066× | 48 | 6.7510 | 2.093× | 48 | 29 | 29 |
| [AM](sum/AM/README.md) | 6.8990 | 2.017× | 48 | 6.8902 | 2.051× | 48 | 29 | 29 |
| [R](sum/R/README.md) | 7.0699 | 1.968× | 48 | 7.0481 | 2.005× | 48 | 29 | 29 |
| [AY](sum/AY/README.md) | 7.7104 | 1.805× | 48 | 7.8585 | 1.798× | 48 | 29 | 29 |
| [BH](sum/BH/README.md) | 7.9497 | 1.750× | 48 | 7.9075 | 1.787× | 48 | 29 | 29 |
| [V](sum/V/README.md) | 8.0566 | 1.727× | 48 | 8.0929 | 1.746× | 48 | 29 | 29 |
| [AS](sum/AS/README.md) | 9.8717 | 1.410× | 48 | 9.8503 | 1.435× | 48 | 29 | 29 |
| [AA](sum/AA/README.md) | 10.9663 | 1.269× | 48 | 11.1330 | 1.269× | 48 | 29 | 29 |
| [G](sum/G/README.md) | 11.1016 | 1.253× | 47 | 11.0485 | 1.279× | 48 | 29 | 29 |
| Original | 13.9154 | 1.000× | 0 | 14.1310 | 1.000× | 0 | 0 | 0 |
