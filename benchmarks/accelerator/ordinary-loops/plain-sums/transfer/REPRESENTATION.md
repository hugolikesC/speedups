# Which version of a calculation exposes a loop?

This comparison was added after observing the method choices. Each submission already included a main solution and a small example checker. Only the main solution was entered in the timed study. No code was rewritten here.

Each cell gives the decision on both input seeds, separated by a slash if they differ. At size 1,000 we also compared all answers to direct execution of both functions. At 100,000 we only queried method selection. The checker was designed for small inputs. A selected method is no evidence of a timing gain.

| Question | Main 1,000 | Check 1,000 | Main 100,000 | Check 100,000 |
| --- | --- | --- | --- | --- |
| [D](applications/D/workload.py) | original | original | original | original |
| [G](applications/G/workload.py) | original | original | original | original |
| [R](applications/R/workload.py) | original | original | original | original |
| [V](applications/V/workload.py) | original | original | original | original |
| [AA](applications/AA/workload.py) | original | original | original | original |
| [AE](applications/AE/workload.py) | original | original | original | original |
| [AM](applications/AM/workload.py) | original | counters | original | counters |
| [AN](applications/AN/workload.py) | original | original | original | original |
| [AS](applications/AS/workload.py) | original | original | original | original |
| [AY](applications/AY/workload.py) | original | original | original | original |
| [BD](applications/BD/workload.py) | original | grid | original | grid |
| [BH](applications/BH/workload.py) | original | original | original | original |
| [BJ](applications/BJ/workload.py) | original | original | original | original |
| [BO](applications/BO/workload.py) | original | original | original | original |
| [BP](applications/BP/workload.py) | original | original | original | original |
| [BQ](applications/BQ/workload.py) | original | original | original | original |
| [BT](applications/BT/workload.py) | original | original | original | original |
| [BU](applications/BU/workload.py) | original | original | original | original |
| [BW](applications/BW/workload.py) | original | original | original | original |
| [BY](applications/BY/workload.py) | original | original | original | original |
| [CI](applications/CI/workload.py) | original | original | original | original |
| [CJ](applications/CJ/workload.py) | original | original | original | original |
| [CO](applications/CO/workload.py) | original | original | original | original |
| [CR](applications/CR/workload.py) | original | original | original | original |

## Programs with a shortcut on both seeds

| Size | Main | Check |
| ---: | ---: | ---: |
| 1,000 | 0 | 2 |
| 100,000 | 0 | 2 |
