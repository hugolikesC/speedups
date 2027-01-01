# Selected launch programs

The [previous study](../../small-spans/MISSES.md) found these 31 cases after its first CPython 3.13 pass. They had a single range with a named argument and still required analysis. The new study uses different seeds. All 31 remain in the timings regardless of the new decision.

The fractions count early returns and arithmetic shortcuts across four passes. The final columns compare each program with 0.43 at size eight from launch to exit.

| Group | Program | New early returns at 8 | Shortcuts at 4,096 | Empty bytecode | Prepared bytecode |
| --- | --- | ---: | ---: | ---: | ---: |
| Combined | [AE](../../combinations/applications/AE/workload.py) | 4/4 | 4/4 | 1.0579–1.1220× | 1.0122–1.0853× |
| Combined | [BJ](../../combinations/applications/BJ/workload.py) | 0/4 | 4/4 | 0.9560–1.0189× | 0.9478–1.0778× |
| Combined | [CI](../../combinations/applications/CI/workload.py) | 0/4 | 4/4 | 0.9571–1.0179× | 0.9484–1.0079× |
| Combined | [R](../../combinations/applications/R/workload.py) | 4/4 | 4/4 | 1.0628–1.1627× | 1.0262–1.0498× |
| Expressions | [AE](../../expressions/applications/AE/workload.py) | 0/4 | 4/4 | 0.9622–0.9892× | 0.9845–1.0263× |
| Expressions | [BD](../../expressions/applications/BD/workload.py) | 4/4 | 4/4 | 0.6192–1.4277× | 0.9333–1.1123× |
| Expressions | [BH](../../expressions/applications/BH/workload.py) | 4/4 | 4/4 | 1.0414–1.0825× | 1.0080–1.0781× |
| Expressions | [BJ](../../expressions/applications/BJ/workload.py) | 0/4 | 4/4 | 0.9696–1.0376× | 0.9215–1.0771× |
| Expressions | [BO](../../expressions/applications/BO/workload.py) | 0/4 | 4/4 | 0.9499–0.9912× | 0.9676–1.0378× |
| Expressions | [BT](../../expressions/applications/BT/workload.py) | 0/4 | 4/4 | 0.9321–1.0251× | 0.8933–1.0857× |
| Expressions | [CR](../../expressions/applications/CR/workload.py) | 0/4 | 4/4 | 0.9721–1.0367× | 0.9555–1.0611× |
| Expressions | [D](../../expressions/applications/D/workload.py) | 4/4 | 4/4 | 1.0227–1.0947× | 0.9398–1.0754× |
| Field | [AS](../../field/applications/AS/workload.py) | 4/4 | 4/4 | 1.0543–1.1133× | 1.0364–1.1224× |
| More combinations | [AE](../../combinations/fresh/AE/workload.py) | 4/4 | 0/4 | 1.0130–1.1520× | 1.0062–1.0917× |
| More combinations | [AS](../../combinations/fresh/AS/workload.py) | 4/4 | 0/4 | 0.7782–1.1205× | 1.0098–1.1595× |
| More combinations | [BT](../../combinations/fresh/BT/workload.py) | 4/4 | 4/4 | 1.0223–1.0597× | 0.9727–1.0561× |
| More combinations | [G](../../combinations/fresh/G/workload.py) | 4/4 | 4/4 | 0.9764–1.0965× | 1.0297–1.1254× |
| Remainders | [BU](../../remainders/applications/BU/workload.py) | 0/4 | 4/4 | 0.9581–1.0057× | 0.9387–1.0318× |
| Routes | [BO](../../routes/applications/BO/workload.py) | 4/4 | 4/4 | 0.9845–1.1313× | 0.9998–1.0851× |
| Routes | [BW](../../routes/applications/BW/workload.py) | 4/4 | 4/4 | 1.0151–1.0522× | 0.9822–1.0593× |
| Routes | [BY](../../routes/applications/BY/workload.py) | 4/4 | 4/4 | 0.9820–1.0757× | 0.9969–1.0943× |
| Routes | [CI](../../routes/applications/CI/workload.py) | 2/4 | 4/4 | 0.9562–1.1200× | 0.9552–1.0813× |
| Routes | [CJ](../../routes/applications/CJ/workload.py) | 4/4 | 4/4 | 0.9819–1.0632× | 1.0075–1.0603× |
| Routes | [CO](../../routes/applications/CO/workload.py) | 4/4 | 4/4 | 0.9979–1.1340× | 1.0169–1.0630× |
| Routes | [CR](../../routes/applications/CR/workload.py) | 4/4 | 4/4 | 0.9845–1.0675× | 1.0473–1.1035× |
| Transfer | [BW](../../routes/transfer/BW/workload.py) | 4/4 | 4/4 | 1.0337–1.0733× | 0.9715–1.0880× |
| Transfer | [BY](../../routes/transfer/BY/workload.py) | 4/4 | 4/4 | 0.9716–1.1037× | 1.0181–1.0744× |
| Transfer | [CI](../../routes/transfer/CI/workload.py) | 2/4 | 4/4 | 0.9910–1.0988× | 0.9675–1.0699× |
| Transfer | [CJ](../../routes/transfer/CJ/workload.py) | 4/4 | 4/4 | 1.0285–1.0853× | 0.9782–1.0573× |
| Transfer | [CO](../../routes/transfer/CO/workload.py) | 4/4 | 4/4 | 0.9630–1.0509× | 1.0307–1.1057× |
| Transfer | [CR](../../routes/transfer/CR/workload.py) | 4/4 | 4/4 | 0.9279–1.1681× | 1.0301–1.1357× |
