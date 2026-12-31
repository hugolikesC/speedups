# Choosing a way to count load levels

[AA](python/AA/README.md) led with 23,684,210 ns over 96 development jobs. [CR](python/CR/README.md) followed with 24,710,623 ns. The two totals are sums of medians across all four input sizes.

The [6,912 development calls](measurements/screen.jsonl) used familiar applications. The [fingerprint](RESERVED.txt) commits the unseen set before measurement. See the [plan](README.md) and [selection code](screen.py). All times are in nanoseconds.

| Method | 4 events | 64 events | 512 events | 2,048 events | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| [AA](python/AA/README.md) | 64,628 | 533,500 | 3,892,083 | 19,193,999 | 23,684,210 |
| [CR](python/CR/README.md) | 54,377 | 551,040 | 4,252,539 | 19,852,667 | 24,710,623 |
| [BQ](python/BQ/README.md) | 96,290 | 655,417 | 4,492,544 | 20,683,082 | 25,927,333 |
| [BD](python/BD/README.md) | 47,665 | 581,083 | 4,518,960 | 21,060,667 | 26,208,375 |
| [CJ](python/CJ/README.md) | 62,621 | 606,710 | 4,519,127 | 21,297,666 | 26,486,124 |
| [BP](python/BP/README.md) | 77,332 | 606,708 | 4,322,457 | 21,514,960 | 26,521,457 |
| [BO](python/BO/README.md) | 57,667 | 642,916 | 4,765,794 | 21,745,455 | 27,211,832 |
| [V](python/V/README.md) | 67,709 | 595,165 | 4,380,834 | 22,332,250 | 27,375,958 |
| [D](python/D/README.md) | 56,456 | 572,585 | 4,548,790 | 22,720,290 | 27,898,121 |
| [BH](python/BH/README.md) | 59,541 | 569,876 | 4,574,580 | 23,198,504 | 28,402,501 |
| [G](python/G/README.md) | 88,792 | 675,628 | 4,895,710 | 23,350,208 | 29,010,338 |
| [CO](python/CO/README.md) | 64,206 | 624,998 | 4,872,419 | 23,810,165 | 29,371,788 |
| [AE](python/AE/README.md) | 59,538 | 563,833 | 5,070,163 | 24,543,372 | 30,236,906 |
| [BY](python/BY/README.md) | 50,583 | 643,790 | 5,133,750 | 25,063,626 | 30,891,749 |
| [AS](python/AS/README.md) | 73,623 | 688,041 | 5,081,793 | 25,862,417 | 31,705,874 |
| [AY](python/AY/README.md) | 67,998 | 591,663 | 4,633,919 | 26,506,291 | 31,799,871 |
| [BU](python/BU/README.md) | 75,500 | 742,544 | 5,270,497 | 25,844,373 | 31,932,914 |
| [AN](python/AN/README.md) | 46,371 | 683,752 | 5,552,122 | 26,978,499 | 33,260,744 |
| [BW](python/BW/README.md) | 46,623 | 639,999 | 5,175,459 | 28,736,997 | 34,599,078 |
| [BJ](python/BJ/README.md) | 80,499 | 705,375 | 5,462,791 | 28,699,083 | 34,947,748 |
| [CI](python/CI/README.md) | 64,753 | 751,499 | 5,698,250 | 28,782,872 | 35,297,374 |
| [AM](python/AM/README.md) | 55,623 | 895,917 | 6,971,749 | 28,679,125 | 36,602,414 |
| [R](python/R/README.md) | 77,002 | 902,248 | 6,950,541 | 28,784,544 | 36,714,335 |
| [BT](python/BT/README.md) | 108,209 | 1,065,666 | 7,906,664 | 31,928,540 | 41,009,079 |
