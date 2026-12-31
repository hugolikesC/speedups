# What if Python already has all the rows?

The [main comparison](RESULTS.md) times full commands. This additional test uses exactly the same files and reference answers. It keeps data as Python tuples and times only each function call through the complete returned tuple. Setup inside the function counts. Imports, preparing tuples, checking results and disposing of the answer do not. Each call starts with no prepared tables or retained query state, but the interpreter and data may be warm. This supplemental comparison was designed after seeing early command results.

[Code and schema assignments](in_memory.py) · [First readings](measurements/memory-1.jsonl) · [Reverse readings](measurements/memory-2.jsonl)

* G is the [general Python method](python/BD/candidate.py) selected on familiar jobs.
* I indexes the tables, removes rows whose subtrees cannot match and aggregates the last table by key. It enumerates viable combinations up to that table. This shortcut already eliminates a potentially large factor from full enumeration.
* X is a hand-written specialist for the fixed structure of one familiar application. Each must accept arbitrary rows with the stated schema. There is no special solver assigned to the reserved jobs or the controlled series.

Seven rounds in shuffled blocks are followed by a second pass in reverse order on CPython 3.15 after 3.13. Each comparison divides the rival’s sum of file medians by G’s sum. Wins and extremes refer to G against the named rival. The all-sizes row for the controlled examples is dominated by large match counts.

| Pass | Set | Size | Rival | Files | Ratio | W / T / L | Minimum | Maximum |
| ---: | --- | ---: | --- | ---: | ---: | --- | ---: | ---: |
| 1 | Reserved | All | I | 72 | 12.522× | 72 / 0 / 0 | 1.747× | 33.681× |
| 1 | Reserved | 16 | I | 24 | 4.275× | 24 / 0 / 0 | 1.747× | 10.526× |
| 1 | Reserved | 1024 | I | 24 | 12.836× | 24 / 0 / 0 | 2.924× | 30.119× |
| 1 | Reserved | 8192 | I | 24 | 12.527× | 24 / 0 / 0 | 2.648× | 33.681× |
| 1 | Familiar | All | I | 72 | 16.609× | 72 / 0 / 0 | 2.006× | 47.590× |
| 1 | Familiar | All | X | 72 | 0.915× | 16 / 0 / 56 | 0.554× | 1.149× |
| 1 | Familiar | 16 | I | 24 | 6.433× | 24 / 0 / 0 | 2.006× | 24.078× |
| 1 | Familiar | 16 | X | 24 | 0.717× | 2 / 0 / 22 | 0.554× | 1.119× |
| 1 | Familiar | 1024 | I | 24 | 16.758× | 24 / 0 / 0 | 3.465× | 38.566× |
| 1 | Familiar | 1024 | X | 24 | 0.937× | 8 / 0 / 16 | 0.578× | 1.109× |
| 1 | Familiar | 8192 | I | 24 | 16.636× | 24 / 0 / 0 | 2.993× | 47.590× |
| 1 | Familiar | 8192 | X | 24 | 0.913× | 6 / 0 / 18 | 0.576× | 1.149× |
| 1 | Controlled | All | I | 7 | 919.562× | 6 / 0 / 1 | 0.967× | 1924.474× |
| 2 | Reserved | All | I | 72 | 11.839× | 72 / 0 / 0 | 1.762× | 29.276× |
| 2 | Reserved | 16 | I | 24 | 4.208× | 24 / 0 / 0 | 1.762× | 10.100× |
| 2 | Reserved | 1024 | I | 24 | 11.756× | 24 / 0 / 0 | 2.909× | 27.747× |
| 2 | Reserved | 8192 | I | 24 | 11.890× | 24 / 0 / 0 | 2.894× | 29.276× |
| 2 | Familiar | All | I | 72 | 15.415× | 72 / 0 / 0 | 2.118× | 41.868× |
| 2 | Familiar | All | X | 72 | 0.829× | 2 / 0 / 70 | 0.457× | 1.049× |
| 2 | Familiar | 16 | I | 24 | 6.065× | 24 / 0 / 0 | 2.118× | 22.461× |
| 2 | Familiar | 16 | X | 24 | 0.667× | 1 / 0 / 23 | 0.479× | 1.049× |
| 2 | Familiar | 1024 | I | 24 | 15.078× | 24 / 0 / 0 | 3.484× | 33.760× |
| 2 | Familiar | 1024 | X | 24 | 0.814× | 0 / 0 / 24 | 0.466× | 0.955× |
| 2 | Familiar | 8192 | I | 24 | 15.500× | 24 / 0 / 0 | 3.260× | 41.868× |
| 2 | Familiar | 8192 | X | 24 | 0.832× | 1 / 0 / 23 | 0.457× | 1.022× |
| 2 | Controlled | All | I | 7 | 759.747× | 6 / 0 / 1 | 0.903× | 1619.579× |

## Pass 1 medians in microseconds

| Set | Application | Size | G | I | Specialist | X |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| Familiar | BT | 16 | 6.000 | 12.125 | [AY](specialists/AY/README.md) | 3.500 |
| Familiar | BU | 16 | 6.333 | 27.042 | [BD](specialists/BD/README.md) | 4.208 |
| Familiar | BW | 16 | 6.167 | 17.125 | [BH](specialists/BH/README.md) | 4.125 |
| Familiar | BY | 16 | 8.833 | 70.542 | [BJ](specialists/BJ/README.md) | 6.500 |
| Familiar | CI | 16 | 8.000 | 103.250 | [BO](specialists/BO/README.md) | 5.500 |
| Familiar | CJ | 16 | 8.792 | 38.500 | [BP](specialists/BP/README.md) | 6.250 |
| Familiar | CO | 16 | 6.667 | 16.459 | [BQ](specialists/BQ/README.md) | 4.208 |
| Familiar | CR | 16 | 7.292 | 14.625 | [BT](specialists/BT/README.md) | 4.042 |
| Familiar | D | 16 | 7.042 | 45.292 | [BU](specialists/BU/README.md) | 5.042 |
| Familiar | G | 16 | 6.083 | 36.708 | [BW](specialists/BW/README.md) | 4.125 |
| Familiar | R | 16 | 11.667 | 280.917 | [BY](specialists/BY/README.md) | 8.791 |
| Familiar | V | 16 | 6.875 | 15.250 | [CI](specialists/CI/README.md) | 3.875 |
| Familiar | AA | 16 | 6.791 | 43.000 | [CJ](specialists/CJ/README.md) | 4.083 |
| Familiar | AE | 16 | 7.708 | 25.791 | [CO](specialists/CO/README.md) | 8.625 |
| Familiar | AM | 16 | 11.208 | 127.417 | [CR](specialists/CR/README.md) | 8.500 |
| Familiar | AN | 16 | 6.917 | 43.458 | [D](specialists/D/README.md) | 4.875 |
| Familiar | AS | 16 | 7.625 | 39.125 | [G](specialists/G/README.md) | 5.958 |
| Familiar | AY | 16 | 7.666 | 22.458 | [R](specialists/R/README.md) | 7.875 |
| Familiar | BD | 16 | 7.916 | 39.834 | [V](specialists/V/README.md) | 6.250 |
| Familiar | BH | 16 | 9.333 | 42.959 | [AA](specialists/AA/README.md) | 6.458 |
| Familiar | BJ | 16 | 5.917 | 14.084 | [AE](specialists/AE/README.md) | 3.291 |
| Familiar | BO | 16 | 9.458 | 59.500 | [AM](specialists/AM/README.md) | 6.000 |
| Familiar | BP | 16 | 10.083 | 44.583 | [AN](specialists/AN/README.md) | 7.500 |
| Familiar | BQ | 16 | 6.458 | 21.875 | [AS](specialists/AS/README.md) | 4.291 |
| Familiar | BT | 1024 | 193.166 | 669.416 | [AY](specialists/AY/README.md) | 166.292 |
| Familiar | BU | 1024 | 117.042 | 1582.625 | [BD](specialists/BD/README.md) | 129.833 |
| Familiar | BW | 1024 | 141.208 | 1165.875 | [BH](specialists/BH/README.md) | 149.042 |
| Familiar | BY | 1024 | 293.208 | 5501.292 | [BJ](specialists/BJ/README.md) | 301.042 |
| Familiar | CI | 1024 | 268.000 | 5008.458 | [BO](specialists/BO/README.md) | 226.041 |
| Familiar | CJ | 1024 | 160.584 | 2353.708 | [BP](specialists/BP/README.md) | 102.667 |
| Familiar | CO | 1024 | 194.250 | 978.916 | [BQ](specialists/BQ/README.md) | 172.709 |
| Familiar | CR | 1024 | 168.458 | 883.875 | [BT](specialists/BT/README.md) | 147.542 |
| Familiar | D | 1024 | 230.000 | 3434.541 | [BU](specialists/BU/README.md) | 226.875 |
| Familiar | G | 1024 | 184.625 | 2625.542 | [BW](specialists/BW/README.md) | 164.000 |
| Familiar | R | 1024 | 318.625 | 6921.000 | [BY](specialists/BY/README.md) | 344.667 |
| Familiar | V | 1024 | 195.708 | 823.583 | [CI](specialists/CI/README.md) | 174.542 |
| Familiar | AA | 1024 | 188.292 | 5252.708 | [CJ](specialists/CJ/README.md) | 108.792 |
| Familiar | AE | 1024 | 227.583 | 2725.208 | [CO](specialists/CO/README.md) | 229.916 |
| Familiar | AM | 1024 | 376.000 | 8027.458 | [CR](specialists/CR/README.md) | 349.625 |
| Familiar | AN | 1024 | 202.333 | 2185.958 | [D](specialists/D/README.md) | 163.083 |
| Familiar | AS | 1024 | 200.458 | 6398.333 | [G](specialists/G/README.md) | 196.958 |
| Familiar | AY | 1024 | 169.250 | 3194.792 | [R](specialists/R/README.md) | 167.959 |
| Familiar | BD | 1024 | 195.875 | 7554.083 | [V](specialists/V/README.md) | 212.875 |
| Familiar | BH | 1024 | 213.791 | 1906.875 | [AA](specialists/AA/README.md) | 234.167 |
| Familiar | BJ | 1024 | 121.625 | 689.292 | [AE](specialists/AE/README.md) | 98.334 |
| Familiar | BO | 1024 | 146.916 | 4680.791 | [AM](specialists/AM/README.md) | 126.125 |
| Familiar | BP | 1024 | 218.333 | 3910.459 | [AN](specialists/AN/README.md) | 216.125 |
| Familiar | BQ | 1024 | 211.583 | 4257.709 | [AS](specialists/AS/README.md) | 214.291 |
| Familiar | BT | 8192 | 1848.958 | 5534.834 | [AY](specialists/AY/README.md) | 1524.833 |
| Familiar | BU | 8192 | 960.417 | 13174.625 | [BD](specialists/BD/README.md) | 1103.750 |
| Familiar | BW | 8192 | 1256.500 | 10056.584 | [BH](specialists/BH/README.md) | 1232.541 |
| Familiar | BY | 8192 | 2949.375 | 49005.125 | [BJ](specialists/BJ/README.md) | 2758.583 |
| Familiar | CI | 8192 | 2264.416 | 40880.542 | [BO](specialists/BO/README.md) | 1880.709 |
| Familiar | CJ | 8192 | 1201.083 | 19965.250 | [BP](specialists/BP/README.md) | 753.875 |
| Familiar | CO | 8192 | 2033.583 | 11164.333 | [BQ](specialists/BQ/README.md) | 1713.083 |
| Familiar | CR | 8192 | 1466.000 | 7190.458 | [BT](specialists/BT/README.md) | 1232.875 |
| Familiar | D | 8192 | 1735.625 | 25512.584 | [BU](specialists/BU/README.md) | 1673.250 |
| Familiar | G | 8192 | 1810.709 | 21576.791 | [BW](specialists/BW/README.md) | 1619.959 |
| Familiar | R | 8192 | 2976.500 | 60434.709 | [BY](specialists/BY/README.md) | 2900.834 |
| Familiar | V | 8192 | 1800.959 | 6837.459 | [CI](specialists/CI/README.md) | 1509.750 |
| Familiar | AA | 8192 | 1284.500 | 44134.792 | [CJ](specialists/CJ/README.md) | 740.292 |
| Familiar | AE | 8192 | 2421.125 | 25310.750 | [CO](specialists/CO/README.md) | 2312.167 |
| Familiar | AM | 8192 | 3188.208 | 54341.750 | [CR](specialists/CR/README.md) | 2854.084 |
| Familiar | AN | 8192 | 1540.375 | 20249.833 | [D](specialists/D/README.md) | 1228.292 |
| Familiar | AS | 8192 | 1326.042 | 59812.042 | [G](specialists/G/README.md) | 1342.542 |
| Familiar | AY | 8192 | 1501.250 | 23983.333 | [R](specialists/R/README.md) | 1447.541 |
| Familiar | BD | 8192 | 1611.042 | 44141.708 | [V](specialists/V/README.md) | 1749.667 |
| Familiar | BH | 8192 | 1737.209 | 14968.917 | [AA](specialists/AA/README.md) | 1787.292 |
| Familiar | BJ | 8192 | 972.333 | 5328.250 | [AE](specialists/AE/README.md) | 783.000 |
| Familiar | BO | 8192 | 1010.542 | 32745.334 | [AM](specialists/AM/README.md) | 936.542 |
| Familiar | BP | 8192 | 1528.875 | 72759.167 | [AN](specialists/AN/README.md) | 1600.084 |
| Familiar | BQ | 8192 | 1761.000 | 32723.541 | [AS](specialists/AS/README.md) | 1847.959 |
| Reserved | D | 16 | 5.833 | 24.625 | — | — |
| Reserved | G | 16 | 8.083 | 85.083 | — | — |
| Reserved | R | 16 | 4.833 | 21.125 | — | — |
| Reserved | V | 16 | 7.416 | 23.875 | — | — |
| Reserved | AA | 16 | 5.666 | 27.250 | — | — |
| Reserved | AE | 16 | 8.625 | 65.125 | — | — |
| Reserved | AM | 16 | 7.792 | 19.625 | — | — |
| Reserved | AN | 16 | 6.250 | 10.916 | — | — |
| Reserved | AS | 16 | 6.167 | 15.291 | — | — |
| Reserved | AY | 16 | 5.417 | 33.542 | — | — |
| Reserved | BD | 16 | 6.208 | 22.167 | — | — |
| Reserved | BH | 16 | 5.667 | 14.375 | — | — |
| Reserved | BJ | 16 | 8.375 | 43.000 | — | — |
| Reserved | BO | 16 | 8.583 | 30.209 | — | — |
| Reserved | BP | 16 | 11.041 | 23.458 | — | — |
| Reserved | BQ | 16 | 6.916 | 27.750 | — | — |
| Reserved | BT | 16 | 7.833 | 26.125 | — | — |
| Reserved | BU | 16 | 6.291 | 20.083 | — | — |
| Reserved | BW | 16 | 6.416 | 33.708 | — | — |
| Reserved | BY | 16 | 7.458 | 29.667 | — | — |
| Reserved | CI | 16 | 6.208 | 12.958 | — | — |
| Reserved | CJ | 16 | 7.500 | 30.791 | — | — |
| Reserved | CO | 16 | 9.375 | 23.084 | — | — |
| Reserved | CR | 16 | 8.250 | 72.375 | — | — |
| Reserved | D | 1024 | 198.125 | 2097.833 | — | — |
| Reserved | G | 1024 | 225.708 | 4705.541 | — | — |
| Reserved | R | 1024 | 190.584 | 5740.208 | — | — |
| Reserved | V | 1024 | 111.875 | 719.709 | — | — |
| Reserved | AA | 1024 | 83.208 | 1661.125 | — | — |
| Reserved | AE | 1024 | 210.208 | 3429.083 | — | — |
| Reserved | AM | 1024 | 135.375 | 1264.500 | — | — |
| Reserved | AN | 1024 | 177.500 | 519.083 | — | — |
| Reserved | AS | 1024 | 234.042 | 947.292 | — | — |
| Reserved | AY | 1024 | 113.583 | 1859.333 | — | — |
| Reserved | BD | 1024 | 148.792 | 1179.458 | — | — |
| Reserved | BH | 1024 | 106.834 | 1254.709 | — | — |
| Reserved | BJ | 1024 | 180.042 | 2243.166 | — | — |
| Reserved | BO | 1024 | 263.666 | 2668.333 | — | — |
| Reserved | BP | 1024 | 106.792 | 2438.584 | — | — |
| Reserved | BQ | 1024 | 119.125 | 1341.958 | — | — |
| Reserved | BT | 1024 | 135.875 | 1418.541 | — | — |
| Reserved | BU | 1024 | 134.500 | 1806.584 | — | — |
| Reserved | BW | 1024 | 155.375 | 2790.000 | — | — |
| Reserved | BY | 1024 | 253.459 | 3281.958 | — | — |
| Reserved | CI | 1024 | 176.625 | 863.000 | — | — |
| Reserved | CJ | 1024 | 169.875 | 2697.041 | — | — |
| Reserved | CO | 1024 | 204.667 | 1102.792 | — | — |
| Reserved | CR | 1024 | 194.625 | 3704.208 | — | — |
| Reserved | D | 8192 | 1756.500 | 18302.416 | — | — |
| Reserved | G | 8192 | 1987.666 | 32072.750 | — | — |
| Reserved | R | 8192 | 1491.167 | 40611.875 | — | — |
| Reserved | V | 8192 | 941.834 | 5959.750 | — | — |
| Reserved | AA | 8192 | 565.833 | 14160.333 | — | — |
| Reserved | AE | 8192 | 1788.875 | 26597.833 | — | — |
| Reserved | AM | 8192 | 1128.166 | 9722.542 | — | — |
| Reserved | AN | 8192 | 1770.041 | 4686.584 | — | — |
| Reserved | AS | 8192 | 2200.250 | 7758.375 | — | — |
| Reserved | AY | 8192 | 996.292 | 17042.125 | — | — |
| Reserved | BD | 8192 | 1103.625 | 9117.000 | — | — |
| Reserved | BH | 8192 | 781.666 | 10324.500 | — | — |
| Reserved | BJ | 8192 | 1371.667 | 17156.625 | — | — |
| Reserved | BO | 8192 | 1840.250 | 21461.708 | — | — |
| Reserved | BP | 8192 | 762.708 | 25688.750 | — | — |
| Reserved | BQ | 8192 | 859.917 | 11889.000 | — | — |
| Reserved | BT | 8192 | 1155.792 | 12973.209 | — | — |
| Reserved | BU | 8192 | 1303.000 | 15508.875 | — | — |
| Reserved | BW | 8192 | 1233.833 | 26413.667 | — | — |
| Reserved | BY | 8192 | 2145.208 | 22721.250 | — | — |
| Reserved | CI | 8192 | 1627.375 | 8503.542 | — | — |
| Reserved | CJ | 8192 | 1090.458 | 19391.083 | — | — |
| Reserved | CO | 8192 | 1864.833 | 9178.792 | — | — |
| Reserved | CR | 8192 | 1695.625 | 31947.542 | — | — |
| Controlled | star | 1 | 3.792 | 3.666 | — | — |
| Controlled | star | 4 | 4.792 | 16.542 | — | — |
| Controlled | star | 8 | 5.417 | 89.792 | — | — |
| Controlled | star | 16 | 7.500 | 651.375 | — | — |
| Controlled | star | 32 | 12.125 | 5098.416 | — | — |
| Controlled | star | 48 | 13.750 | 16644.417 | — | — |
| Controlled | star | 64 | 20.958 | 40333.125 | — | — |

## Pass 2 medians in microseconds

| Set | Application | Size | G | I | Specialist | X |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| Familiar | BT | 16 | 5.667 | 12.000 | [AY](specialists/AY/README.md) | 3.375 |
| Familiar | BU | 16 | 5.875 | 25.334 | [BD](specialists/BD/README.md) | 3.750 |
| Familiar | BW | 16 | 6.292 | 16.959 | [BH](specialists/BH/README.md) | 3.458 |
| Familiar | BY | 16 | 8.709 | 70.500 | [BJ](specialists/BJ/README.md) | 6.042 |
| Familiar | CI | 16 | 8.042 | 94.083 | [BO](specialists/BO/README.md) | 4.792 |
| Familiar | CJ | 16 | 8.834 | 38.333 | [BP](specialists/BP/README.md) | 5.958 |
| Familiar | CO | 16 | 6.875 | 17.958 | [BQ](specialists/BQ/README.md) | 4.750 |
| Familiar | CR | 16 | 6.792 | 14.625 | [BT](specialists/BT/README.md) | 3.583 |
| Familiar | D | 16 | 6.834 | 44.667 | [BU](specialists/BU/README.md) | 3.875 |
| Familiar | G | 16 | 6.250 | 34.458 | [BW](specialists/BW/README.md) | 3.958 |
| Familiar | R | 16 | 10.084 | 226.500 | [BY](specialists/BY/README.md) | 7.375 |
| Familiar | V | 16 | 7.167 | 16.541 | [CI](specialists/CI/README.md) | 3.875 |
| Familiar | AA | 16 | 7.042 | 41.708 | [CJ](specialists/CJ/README.md) | 3.375 |
| Familiar | AE | 16 | 7.708 | 26.083 | [CO](specialists/CO/README.md) | 8.083 |
| Familiar | AM | 16 | 10.916 | 119.000 | [CR](specialists/CR/README.md) | 7.875 |
| Familiar | AN | 16 | 6.708 | 40.750 | [D](specialists/D/README.md) | 4.166 |
| Familiar | AS | 16 | 7.875 | 38.958 | [G](specialists/G/README.md) | 5.750 |
| Familiar | AY | 16 | 7.542 | 20.208 | [R](specialists/R/README.md) | 7.250 |
| Familiar | BD | 16 | 8.666 | 38.583 | [V](specialists/V/README.md) | 6.125 |
| Familiar | BH | 16 | 8.958 | 40.958 | [AA](specialists/AA/README.md) | 5.709 |
| Familiar | BJ | 16 | 6.416 | 14.750 | [AE](specialists/AE/README.md) | 3.417 |
| Familiar | BO | 16 | 9.833 | 60.250 | [AM](specialists/AM/README.md) | 6.208 |
| Familiar | BP | 16 | 9.250 | 44.709 | [AN](specialists/AN/README.md) | 6.541 |
| Familiar | BQ | 16 | 6.291 | 21.792 | [AS](specialists/AS/README.md) | 3.917 |
| Familiar | BT | 1024 | 187.166 | 652.125 | [AY](specialists/AY/README.md) | 154.542 |
| Familiar | BU | 1024 | 121.542 | 1494.875 | [BD](specialists/BD/README.md) | 113.417 |
| Familiar | BW | 1024 | 139.458 | 1037.750 | [BH](specialists/BH/README.md) | 101.958 |
| Familiar | BY | 1024 | 318.792 | 5250.250 | [BJ](specialists/BJ/README.md) | 300.834 |
| Familiar | CI | 1024 | 261.084 | 4681.250 | [BO](specialists/BO/README.md) | 192.834 |
| Familiar | CJ | 1024 | 163.750 | 2144.792 | [BP](specialists/BP/README.md) | 87.084 |
| Familiar | CO | 1024 | 196.667 | 980.166 | [BQ](specialists/BQ/README.md) | 160.291 |
| Familiar | CR | 1024 | 176.958 | 861.083 | [BT](specialists/BT/README.md) | 140.333 |
| Familiar | D | 1024 | 234.458 | 3092.375 | [BU](specialists/BU/README.md) | 154.458 |
| Familiar | G | 1024 | 191.042 | 2368.417 | [BW](specialists/BW/README.md) | 151.458 |
| Familiar | R | 1024 | 339.333 | 6470.708 | [BY](specialists/BY/README.md) | 305.166 |
| Familiar | V | 1024 | 208.209 | 851.166 | [CI](specialists/CI/README.md) | 172.000 |
| Familiar | AA | 1024 | 178.334 | 4525.125 | [CJ](specialists/CJ/README.md) | 83.083 |
| Familiar | AE | 1024 | 278.833 | 2848.375 | [CO](specialists/CO/README.md) | 266.333 |
| Familiar | AM | 1024 | 388.708 | 7450.125 | [CR](specialists/CR/README.md) | 326.542 |
| Familiar | AN | 1024 | 203.041 | 2122.167 | [D](specialists/D/README.md) | 141.208 |
| Familiar | AS | 1024 | 195.208 | 5715.208 | [G](specialists/G/README.md) | 171.750 |
| Familiar | AY | 1024 | 155.209 | 2984.208 | [R](specialists/R/README.md) | 145.542 |
| Familiar | BD | 1024 | 195.167 | 6588.875 | [V](specialists/V/README.md) | 183.500 |
| Familiar | BH | 1024 | 205.708 | 1813.500 | [AA](specialists/AA/README.md) | 175.917 |
| Familiar | BJ | 1024 | 127.500 | 677.083 | [AE](specialists/AE/README.md) | 98.584 |
| Familiar | BO | 1024 | 145.209 | 4031.625 | [AM](specialists/AM/README.md) | 102.458 |
| Familiar | BP | 1024 | 214.708 | 3551.125 | [AN](specialists/AN/README.md) | 180.125 |
| Familiar | BQ | 1024 | 225.167 | 3968.708 | [AS](specialists/AS/README.md) | 200.875 |
| Familiar | BT | 8192 | 1708.208 | 5567.958 | [AY](specialists/AY/README.md) | 1428.625 |
| Familiar | BU | 8192 | 1017.917 | 12474.541 | [BD](specialists/BD/README.md) | 936.167 |
| Familiar | BW | 8192 | 1240.167 | 8898.834 | [BH](specialists/BH/README.md) | 866.459 |
| Familiar | BY | 8192 | 2782.791 | 43588.834 | [BJ](specialists/BJ/README.md) | 2645.083 |
| Familiar | CI | 8192 | 2260.333 | 38441.542 | [BO](specialists/BO/README.md) | 1679.083 |
| Familiar | CJ | 8192 | 1209.125 | 18554.000 | [BP](specialists/BP/README.md) | 552.666 |
| Familiar | CO | 8192 | 1824.959 | 8687.083 | [BQ](specialists/BQ/README.md) | 1493.125 |
| Familiar | CR | 8192 | 1386.708 | 7000.500 | [BT](specialists/BT/README.md) | 1174.375 |
| Familiar | D | 8192 | 1650.708 | 23765.333 | [BU](specialists/BU/README.md) | 1061.834 |
| Familiar | G | 8192 | 1582.625 | 18230.083 | [BW](specialists/BW/README.md) | 1378.416 |
| Familiar | R | 8192 | 3029.375 | 52781.792 | [BY](specialists/BY/README.md) | 2830.291 |
| Familiar | V | 8192 | 1715.333 | 6959.000 | [CI](specialists/CI/README.md) | 1468.417 |
| Familiar | AA | 8192 | 1282.334 | 39606.000 | [CJ](specialists/CJ/README.md) | 607.375 |
| Familiar | AE | 8192 | 2068.834 | 22665.042 | [CO](specialists/CO/README.md) | 2113.417 |
| Familiar | AM | 8192 | 3071.292 | 49048.958 | [CR](specialists/CR/README.md) | 2747.292 |
| Familiar | AN | 8192 | 1533.916 | 18645.250 | [D](specialists/D/README.md) | 1005.792 |
| Familiar | AS | 8192 | 1148.625 | 48090.292 | [G](specialists/G/README.md) | 1010.084 |
| Familiar | AY | 8192 | 1306.708 | 20018.458 | [R](specialists/R/README.md) | 1160.917 |
| Familiar | BD | 8192 | 1441.875 | 38547.791 | [V](specialists/V/README.md) | 1439.750 |
| Familiar | BH | 8192 | 1763.875 | 14766.000 | [AA](specialists/AA/README.md) | 1423.209 |
| Familiar | BJ | 8192 | 981.250 | 5212.959 | [AE](specialists/AE/README.md) | 730.291 |
| Familiar | BO | 8192 | 1008.125 | 29374.916 | [AM](specialists/AM/README.md) | 758.000 |
| Familiar | BP | 8192 | 1537.458 | 63405.167 | [AN](specialists/AN/README.md) | 1354.708 |
| Familiar | BQ | 8192 | 1734.458 | 30126.708 | [AS](specialists/AS/README.md) | 1635.958 |
| Reserved | D | 16 | 5.917 | 24.375 | — | — |
| Reserved | G | 16 | 7.958 | 80.375 | — | — |
| Reserved | R | 16 | 4.917 | 20.542 | — | — |
| Reserved | V | 16 | 6.125 | 20.417 | — | — |
| Reserved | AA | 16 | 5.625 | 26.917 | — | — |
| Reserved | AE | 16 | 8.625 | 62.333 | — | — |
| Reserved | AM | 16 | 7.833 | 20.417 | — | — |
| Reserved | AN | 16 | 6.292 | 11.084 | — | — |
| Reserved | AS | 16 | 6.375 | 15.625 | — | — |
| Reserved | AY | 16 | 5.708 | 32.250 | — | — |
| Reserved | BD | 16 | 6.208 | 21.792 | — | — |
| Reserved | BH | 16 | 5.041 | 13.625 | — | — |
| Reserved | BJ | 16 | 8.750 | 41.958 | — | — |
| Reserved | BO | 16 | 8.791 | 30.250 | — | — |
| Reserved | BP | 16 | 10.417 | 24.000 | — | — |
| Reserved | BQ | 16 | 7.083 | 28.209 | — | — |
| Reserved | BT | 16 | 7.916 | 25.667 | — | — |
| Reserved | BU | 16 | 6.167 | 20.375 | — | — |
| Reserved | BW | 16 | 6.250 | 32.875 | — | — |
| Reserved | BY | 16 | 7.709 | 29.584 | — | — |
| Reserved | CI | 16 | 6.334 | 13.291 | — | — |
| Reserved | CJ | 16 | 7.042 | 29.583 | — | — |
| Reserved | CO | 16 | 9.125 | 23.792 | — | — |
| Reserved | CR | 16 | 8.166 | 67.666 | — | — |
| Reserved | D | 1024 | 211.125 | 2023.000 | — | — |
| Reserved | G | 1024 | 229.708 | 4284.875 | — | — |
| Reserved | R | 1024 | 196.042 | 5439.667 | — | — |
| Reserved | V | 1024 | 115.125 | 685.500 | — | — |
| Reserved | AA | 1024 | 87.375 | 1559.125 | — | — |
| Reserved | AE | 1024 | 202.875 | 3128.042 | — | — |
| Reserved | AM | 1024 | 144.292 | 1262.250 | — | — |
| Reserved | AN | 1024 | 183.958 | 535.208 | — | — |
| Reserved | AS | 1024 | 211.625 | 815.542 | — | — |
| Reserved | AY | 1024 | 121.750 | 1780.834 | — | — |
| Reserved | BD | 1024 | 155.292 | 1108.500 | — | — |
| Reserved | BH | 1024 | 110.417 | 1150.875 | — | — |
| Reserved | BJ | 1024 | 181.958 | 2102.875 | — | — |
| Reserved | BO | 1024 | 251.000 | 2372.167 | — | — |
| Reserved | BP | 1024 | 117.709 | 2239.458 | — | — |
| Reserved | BQ | 1024 | 127.542 | 1270.916 | — | — |
| Reserved | BT | 1024 | 139.583 | 1357.542 | — | — |
| Reserved | BU | 1024 | 146.667 | 1657.750 | — | — |
| Reserved | BW | 1024 | 161.750 | 2500.708 | — | — |
| Reserved | BY | 1024 | 229.708 | 2875.833 | — | — |
| Reserved | CI | 1024 | 185.334 | 854.625 | — | — |
| Reserved | CJ | 1024 | 149.375 | 2390.208 | — | — |
| Reserved | CO | 1024 | 211.375 | 1087.625 | — | — |
| Reserved | CR | 1024 | 213.125 | 3535.958 | — | — |
| Reserved | D | 8192 | 1744.083 | 17156.167 | — | — |
| Reserved | G | 8192 | 1846.542 | 29772.500 | — | — |
| Reserved | R | 8192 | 1484.792 | 36892.917 | — | — |
| Reserved | V | 8192 | 936.167 | 5594.833 | — | — |
| Reserved | AA | 8192 | 607.208 | 13287.334 | — | — |
| Reserved | AE | 8192 | 1572.333 | 24039.250 | — | — |
| Reserved | AM | 8192 | 1150.667 | 9701.625 | — | — |
| Reserved | AN | 8192 | 1474.917 | 4268.625 | — | — |
| Reserved | AS | 8192 | 2127.250 | 7493.917 | — | — |
| Reserved | AY | 8192 | 976.917 | 16001.709 | — | — |
| Reserved | BD | 8192 | 1123.667 | 8346.792 | — | — |
| Reserved | BH | 8192 | 807.917 | 9182.250 | — | — |
| Reserved | BJ | 8192 | 1452.333 | 16337.708 | — | — |
| Reserved | BO | 8192 | 1788.750 | 19430.875 | — | — |
| Reserved | BP | 8192 | 768.916 | 22510.875 | — | — |
| Reserved | BQ | 8192 | 912.125 | 11199.417 | — | — |
| Reserved | BT | 8192 | 1123.209 | 11509.584 | — | — |
| Reserved | BU | 8192 | 1198.250 | 13585.000 | — | — |
| Reserved | BW | 8192 | 1135.792 | 22140.458 | — | — |
| Reserved | BY | 8192 | 1951.375 | 21243.708 | — | — |
| Reserved | CI | 8192 | 1594.667 | 7521.917 | — | — |
| Reserved | CJ | 8192 | 1035.333 | 17579.333 | — | — |
| Reserved | CO | 8192 | 1705.625 | 8623.000 | — | — |
| Reserved | CR | 8192 | 1697.208 | 29643.333 | — | — |
| Controlled | star | 1 | 3.875 | 3.500 | — | — |
| Controlled | star | 4 | 4.708 | 15.958 | — | — |
| Controlled | star | 8 | 5.417 | 79.291 | — | — |
| Controlled | star | 16 | 7.333 | 550.083 | — | — |
| Controlled | star | 32 | 12.000 | 4327.458 | — | — |
| Controlled | star | 48 | 14.042 | 13676.500 | — | — |
| Controlled | star | 64 | 20.167 | 32662.041 | — | — |
