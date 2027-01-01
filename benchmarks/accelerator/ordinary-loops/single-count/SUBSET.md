# Selected launch programs

The [previous study](../small-spans/MISSES.md) found these 31 cases after its first CPython 3.13 pass. They had a single range with a named argument and still required analysis. The new study uses different seeds. All 31 remain in the timings regardless of the new decision.

The fractions count early returns and arithmetic shortcuts across four passes. The final columns compare each program with 0.43 at size eight from launch to exit.

| Group | Program | New early returns at 8 | Shortcuts at 4,096 | Empty bytecode | Prepared bytecode |
| --- | --- | ---: | ---: | ---: | ---: |
| Combined | [AE](../combinations/applications/AE/workload.py) | 4/4 | 4/4 | 1.0510–1.1696× | 1.0480–1.0750× |
| Combined | [BJ](../combinations/applications/BJ/workload.py) | 0/4 | 4/4 | 0.9770–1.0603× | 0.9813–1.0558× |
| Combined | [CI](../combinations/applications/CI/workload.py) | 0/4 | 4/4 | 0.9757–1.0054× | 0.9762–1.0282× |
| Combined | [R](../combinations/applications/R/workload.py) | 4/4 | 4/4 | 1.0325–1.1278× | 1.0014–1.1096× |
| Expressions | [AE](../expressions/applications/AE/workload.py) | 0/4 | 4/4 | 0.9215–1.0256× | 0.8408–0.9887× |
| Expressions | [BD](../expressions/applications/BD/workload.py) | 4/4 | 4/4 | 1.0182–1.1286× | 0.9915–1.0636× |
| Expressions | [BH](../expressions/applications/BH/workload.py) | 4/4 | 4/4 | 0.9840–1.0647× | 0.9200–1.0716× |
| Expressions | [BJ](../expressions/applications/BJ/workload.py) | 0/4 | 4/4 | 0.9885–1.0754× | 1.0024–1.0263× |
| Expressions | [BO](../expressions/applications/BO/workload.py) | 0/4 | 4/4 | 0.9763–1.0472× | 0.9834–1.0913× |
| Expressions | [BT](../expressions/applications/BT/workload.py) | 0/4 | 4/4 | 0.9768–1.0545× | 0.9615–1.0439× |
| Expressions | [CR](../expressions/applications/CR/workload.py) | 0/4 | 4/4 | 0.9864–1.1257× | 0.9501–1.0291× |
| Expressions | [D](../expressions/applications/D/workload.py) | 4/4 | 4/4 | 1.0179–1.0637× | 0.9673–1.1618× |
| Field | [AS](../field/applications/AS/workload.py) | 4/4 | 4/4 | 1.0868–1.2604× | 0.9594–1.1076× |
| More combinations | [AE](../combinations/fresh/AE/workload.py) | 4/4 | 0/4 | 0.9960–1.1971× | 1.0151–1.0500× |
| More combinations | [AS](../combinations/fresh/AS/workload.py) | 4/4 | 0/4 | 1.0479–1.1511× | 0.9789–1.1076× |
| More combinations | [BT](../combinations/fresh/BT/workload.py) | 4/4 | 4/4 | 1.0130–1.0897× | 0.8850–1.0550× |
| More combinations | [G](../combinations/fresh/G/workload.py) | 4/4 | 4/4 | 1.0052–1.1049× | 1.0100–1.0509× |
| Remainders | [BU](../remainders/applications/BU/workload.py) | 0/4 | 4/4 | 0.9409–1.0014× | 0.9560–1.0375× |
| Routes | [BO](../routes/applications/BO/workload.py) | 4/4 | 4/4 | 1.0461–1.1290× | 1.0129–1.0912× |
| Routes | [BW](../routes/applications/BW/workload.py) | 4/4 | 4/4 | 1.0606–1.1280× | 0.9668–1.0626× |
| Routes | [BY](../routes/applications/BY/workload.py) | 4/4 | 4/4 | 0.9870–1.1282× | 1.0188–1.1013× |
| Routes | [CI](../routes/applications/CI/workload.py) | 2/4 | 4/4 | 0.9724–1.0431× | 0.9202–1.0827× |
| Routes | [CJ](../routes/applications/CJ/workload.py) | 4/4 | 4/4 | 0.9985–1.0600× | 1.0135–1.0445× |
| Routes | [CO](../routes/applications/CO/workload.py) | 4/4 | 4/4 | 0.9837–1.0900× | 1.0119–1.1003× |
| Routes | [CR](../routes/applications/CR/workload.py) | 4/4 | 4/4 | 1.0261–1.0784× | 1.0140–1.1295× |
| Transfer | [BW](../routes/transfer/BW/workload.py) | 4/4 | 4/4 | 1.0075–1.0480× | 1.0344–1.0600× |
| Transfer | [BY](../routes/transfer/BY/workload.py) | 4/4 | 4/4 | 1.0308–1.0693× | 1.0245–1.0977× |
| Transfer | [CI](../routes/transfer/CI/workload.py) | 2/4 | 4/4 | 0.9505–1.0881× | 0.9617–1.0926× |
| Transfer | [CJ](../routes/transfer/CJ/workload.py) | 4/4 | 4/4 | 1.0056–1.0850× | 1.0373–1.0536× |
| Transfer | [CO](../routes/transfer/CO/workload.py) | 4/4 | 4/4 | 0.9793–1.0791× | 1.0590–1.0782× |
| Transfer | [CR](../routes/transfer/CR/workload.py) | 4/4 | 4/4 | 1.0456–1.0917× | 1.0026–1.1378× |
