# How often did a shortcut apply?

[Plan](PLAN.md) · [Checks](check.py) · [Runner](measure.py) · [Pass 1](measurements/broad-1.jsonl) · [Pass 2](measurements/broad-2.jsonl) · [Report code](audit.py)

Only 1 of 24 tasks used a shortcut on both sets of large inputs. Task [R](applications/R/workload.py) counts occupied spaces over successive days at a market. Task [BH](applications/BH/workload.py) measures how far a moving carriage strays from its path. It took the shortcut only on pass 2. Both used the rounded calculation. At size 64 every task ran its original code after analysis.

## Time and coverage

O is the original function, W the wrapper including analysis, and S a specialist written for that task. Each time is the mean of 24 task medians in milliseconds. Each median uses three observations. The route describes the wrapper's choice.

| Setting | Size | Pass | O ms | W ms | S ms | Rounded | Original |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fresh launch | 64 | 1 | 43.889335 | 46.772788 | 42.350158 | 0 | 24 |
| Fresh launch | 64 | 2 | 47.480021 | 45.612849 | 41.514452 | 0 | 24 |
| Fresh launch | 100,000 | 1 | 65.308337 | 65.310967 | 55.039210 | 1 | 23 |
| Fresh launch | 100,000 | 2 | 67.350974 | 73.552728 | 56.316240 | 2 | 22 |
| In memory | 64 | 1 | 0.004991 | 0.178870 | 0.004368 | 0 | 24 |
| In memory | 64 | 2 | 0.004429 | 0.178884 | 0.004005 | 0 | 24 |
| In memory | 100,000 | 1 | 10.123564 | 10.464316 | 4.578330 | 1 | 23 |
| In memory | 100,000 | 2 | 8.902304 | 8.397373 | 3.955453 | 2 | 22 |

## How the methods compare

Each cell gives the ratio of summed task medians followed by the median of the 24 individual ratios. The first gives more weight to long tasks. The second gives each task equal weight. Above one favors the denominator. For example, W/S above one favors the specialist. Each comparison uses the recorded times directly.

| Setting | Size | Pass | O/W | O/S | W/S |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fresh launch | 64 | 1 | 0.938× / 0.943× | 1.036× / 1.063× | 1.104× / 1.101× |
| Fresh launch | 64 | 2 | 1.041× / 0.957× | 1.144× / 1.092× | 1.099× / 1.133× |
| Fresh launch | 100,000 | 1 | 1.000× / 1.006× | 1.187× / 1.143× | 1.187× / 1.184× |
| Fresh launch | 100,000 | 2 | 0.916× / 1.000× | 1.196× / 1.143× | 1.306× / 1.170× |
| In memory | 64 | 1 | 0.028× / 0.023× | 1.143× / 1.115× | 40.950× / 57.483× |
| In memory | 64 | 2 | 0.025× / 0.017× | 1.106× / 1.068× | 44.662× / 79.837× |
| In memory | 100,000 | 1 | 0.967× / 0.955× | 2.211× / 2.140× | 2.286× / 2.354× |
| In memory | 100,000 | 2 | 1.060× / 0.964× | 2.251× / 1.877× | 2.123× / 2.377× |

## Tasks clearing the 10% margin

A win means the numerator took at least 1.10 times as long as the denominator on both passes. A loss requires the same margin in reverse on both. Mixed covers everything else, including ties. Counts use unrounded times.

| Setting | Size | Ratio | Wins | Mixed | Losses |
| --- | ---: | --- | ---: | ---: | ---: |
| Fresh launch | 64 | O/W | 0 | 24 | 0 |
| Fresh launch | 64 | O/S | 1 | 23 | 0 |
| Fresh launch | 64 | W/S | 6 | 18 | 0 |
| Fresh launch | 100,000 | O/W | 1 | 23 | 0 |
| Fresh launch | 100,000 | O/S | 12 | 12 | 0 |
| Fresh launch | 100,000 | W/S | 15 | 9 | 0 |
| In memory | 64 | O/W | 0 | 0 | 24 |
| In memory | 64 | O/S | 10 | 9 | 5 |
| In memory | 64 | W/S | 22 | 1 | 1 |
| In memory | 100,000 | O/W | 1 | 22 | 1 |
| In memory | 100,000 | O/S | 20 | 4 | 0 |
| In memory | 100,000 | W/S | 21 | 3 | 0 |

## What the clock includes

Each pass contains 432 fresh launches and 432 in-memory calls. Each setting covers 24 tasks at two sizes with three methods and three trials. Input generation stayed outside both clocks. In memory the modules were available and each wrapper trial built a new wrapper before calling it.

Fresh launches include startup, module imports, reading the same JSON, printing the integer and exiting. Only W imports the accelerator. The original modules can also import tools for generating test data. For example, the [temperature workload](applications/D/workload.py) imports Random from Python’s random module. Its [specialist](specialists/D/specialist.py) omits that import. Such startup differences also contribute to the measured gap. Bytecode was prepared and files could stay cached.

Both passes ran on Apple Silicon under macOS. Pass 1 used Python 3.13.18 and seed 83122217. Pass 2 used Python 3.15.3 and seed 182538317 and reversed the task and method orders. These changes make it hard to isolate the cause of a difference between passes.

The project chose these examples and explored eligibility before timing. Coverage here cannot predict the fraction of functions in another project that would benefit. A hand-written specialist shows what was possible with knowledge of one problem. The wrapper had no way to select those specialists.

## Reproduction

Run these checks from this directory in a trusted checkout. Replay rebuilds inputs, checks source and input hashes, answers, routes and record order, then groups the stored observations without timing new runs.

~~~sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py report
python3 -IBS -bb audit.py verify
~~~

For independent measurements set PY313 and PY315 to the interpreter paths for the versions above. These commands leave the published records intact.

~~~sh
work=$(mktemp -d)
"$PY313" -IBS -bb measure.py --turn 1 --dest "$work/broad-1.jsonl"
"$PY315" -IBS -bb measure.py --turn 2 --dest "$work/broad-2.jsonl"
~~~

## Individual tasks

Each pair shows pass 1 followed by pass 2. The task links open the original functions. The last three columns include the two-pass decision.

### Fresh launch at 64

| Task | Specialist | Route | O ms | W ms | S ms | O/W | O/S | W/S |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](applications/D/workload.py) | [Code](specialists/D/specialist.py) | original / original | 40.233416 / 39.829458 | 44.177291 / 42.910625 | 37.781125 / 41.742042 | 0.911× / 0.928× (mixed) | 1.065× / 0.954× (mixed) | 1.169× / 1.028× (mixed) |
| [G](applications/G/workload.py) | [Code](specialists/G/specialist.py) | original / original | 43.076750 / 44.210541 | 42.299583 / 47.671417 | 38.471250 / 50.337167 | 1.018× / 0.927× (mixed) | 1.120× / 0.878× (mixed) | 1.100× / 0.947× (mixed) |
| [R](applications/R/workload.py) | [Code](specialists/R/specialist.py) | original / original | 41.317167 / 44.080208 | 44.001500 / 48.074208 | 38.138000 / 38.195834 | 0.939× / 0.917× (mixed) | 1.083× / 1.154× (mixed) | 1.154× / 1.259× (win) |
| [V](applications/V/workload.py) | [Code](specialists/V/specialist.py) | original / original | 51.055792 / 40.833125 | 47.520959 / 43.678958 | 48.589125 / 36.337000 | 1.074× / 0.935× (mixed) | 1.051× / 1.124× (mixed) | 0.978× / 1.202× (mixed) |
| [AA](applications/AA/workload.py) | [Code](specialists/AA/specialist.py) | original / original | 40.679083 / 41.622500 | 56.749625 / 41.981500 | 38.922042 / 40.267333 | 0.717× / 0.991× (mixed) | 1.045× / 1.034× (mixed) | 1.458× / 1.043× (mixed) |
| [AE](applications/AE/workload.py) | [Code](specialists/AE/specialist.py) | original / original | 42.331792 / 40.417334 | 46.182792 / 42.152416 | 48.191125 / 42.903500 | 0.917× / 0.959× (mixed) | 0.878× / 0.942× (mixed) | 0.958× / 0.982× (mixed) |
| [AM](applications/AM/workload.py) | [Code](specialists/AM/specialist.py) | original / original | 43.939000 / 51.695000 | 43.861875 / 44.187917 | 37.899292 / 55.763292 | 1.002× / 1.170× (mixed) | 1.159× / 0.927× (mixed) | 1.157× / 0.792× (mixed) |
| [AN](applications/AN/workload.py) | [Code](specialists/AN/specialist.py) | original / original | 41.872042 / 44.707875 | 44.219916 / 43.309834 | 41.719084 / 38.251458 | 0.947× / 1.032× (mixed) | 1.004× / 1.169× (mixed) | 1.060× / 1.132× (mixed) |
| [AS](applications/AS/workload.py) | [Code](specialists/AS/specialist.py) | original / original | 43.776708 / 45.688500 | 41.477250 / 75.225375 | 40.342208 / 38.525708 | 1.055× / 0.607× (mixed) | 1.085× / 1.186× (mixed) | 1.028× / 1.953× (mixed) |
| [AY](applications/AY/workload.py) | [Code](specialists/AY/specialist.py) | original / original | 48.308666 / 167.864750 | 53.857875 / 62.947375 | 56.264583 / 82.776625 | 0.897× / 2.667× (mixed) | 0.859× / 2.028× (mixed) | 0.957× / 0.760× (mixed) |
| [BD](applications/BD/workload.py) | [Code](specialists/BD/specialist.py) | original / original | 47.858250 / 38.830750 | 51.439666 / 40.643792 | 41.271834 / 37.421084 | 0.930× / 0.955× (mixed) | 1.160× / 1.038× (mixed) | 1.246× / 1.086× (mixed) |
| [BH](applications/BH/workload.py) | [Code](specialists/BH/specialist.py) | original / original | 41.375041 / 38.376000 | 44.986041 / 41.236334 | 43.139000 / 34.865834 | 0.920× / 0.931× (mixed) | 0.959× / 1.101× (mixed) | 1.043× / 1.183× (mixed) |
| [BJ](applications/BJ/workload.py) | [Code](specialists/BJ/specialist.py) | original / original | 39.569208 / 42.542083 | 42.528209 / 43.605083 | 37.870625 / 37.485042 | 0.930× / 0.976× (mixed) | 1.045× / 1.135× (mixed) | 1.123× / 1.163× (win) |
| [BO](applications/BO/workload.py) | [Code](specialists/BO/specialist.py) | original / original | 48.267375 / 41.360333 | 49.339750 / 44.813792 | 44.872416 / 40.660708 | 0.978× / 0.923× (mixed) | 1.076× / 1.017× (mixed) | 1.100× / 1.102× (mixed) |
| [BP](applications/BP/workload.py) | [Code](specialists/BP/specialist.py) | original / original | 37.673875 / 41.910083 | 39.457834 / 45.747209 | 39.115834 / 37.239000 | 0.955× / 0.916× (mixed) | 0.963× / 1.125× (mixed) | 1.009× / 1.228× (mixed) |
| [BQ](applications/BQ/workload.py) | [Code](specialists/BQ/specialist.py) | original / original | 46.890709 / 45.828917 | 49.447250 / 51.136500 | 45.547084 / 39.487500 | 0.948× / 0.896× (mixed) | 1.029× / 1.161× (mixed) | 1.086× / 1.295× (mixed) |
| [BT](applications/BT/workload.py) | [Code](specialists/BT/specialist.py) | original / original | 40.179083 / 40.702500 | 45.131500 / 41.203792 | 44.984208 / 36.114709 | 0.890× / 0.988× (mixed) | 0.893× / 1.127× (mixed) | 1.003× / 1.141× (mixed) |
| [BU](applications/BU/workload.py) | [Code](specialists/BU/specialist.py) | original / original | 42.161042 / 36.942917 | 44.258750 / 38.387458 | 40.149042 / 33.859917 | 0.953× / 0.962× (mixed) | 1.050× / 1.091× (mixed) | 1.102× / 1.134× (win) |
| [BW](applications/BW/workload.py) | [Code](specialists/BW/specialist.py) | original / original | 40.605500 / 40.321958 | 43.300709 / 44.172042 | 38.167708 / 37.265500 | 0.938× / 0.913× (mixed) | 1.064× / 1.082× (mixed) | 1.134× / 1.185× (win) |
| [BY](applications/BY/workload.py) | [Code](specialists/BY/specialist.py) | original / original | 44.959041 / 44.641625 | 46.481417 / 42.785375 | 41.498708 / 43.036042 | 0.967× / 1.043× (mixed) | 1.083× / 1.037× (mixed) | 1.120× / 0.994× (mixed) |
| [CI](applications/CI/workload.py) | [Code](specialists/CI/specialist.py) | original / original | 52.228083 / 38.293458 | 54.408042 / 41.295291 | 48.082875 / 36.213625 | 0.960× / 0.927× (mixed) | 1.086× / 1.057× (mixed) | 1.132× / 1.140× (win) |
| [CJ](applications/CJ/workload.py) | [Code](specialists/CJ/specialist.py) | original / original | 47.691708 / 43.128292 | 48.201208 / 43.509792 | 44.833250 / 42.182834 | 0.989× / 0.991× (mixed) | 1.064× / 1.022× (mixed) | 1.075× / 1.031× (mixed) |
| [CO](applications/CO/workload.py) | [Code](specialists/CO/specialist.py) | original / original | 42.438000 / 42.448417 | 48.177708 / 41.535292 | 38.331166 / 35.813375 | 0.881× / 1.022× (mixed) | 1.107× / 1.185× (win) | 1.257× / 1.160× (win) |
| [CR](applications/CR/workload.py) | [Code](specialists/CR/specialist.py) | original / original | 44.856708 / 43.243875 | 51.040167 / 42.497000 | 42.222208 / 39.601709 | 0.879× / 1.018× (mixed) | 1.062× / 1.092× (mixed) | 1.209× / 1.073× (mixed) |

### Fresh launch at 100,000

| Task | Specialist | Route | O ms | W ms | S ms | O/W | O/S | W/S |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](applications/D/workload.py) | [Code](specialists/D/specialist.py) | original / original | 67.511334 / 51.740500 | 56.165709 / 56.994083 | 62.077209 / 52.775625 | 1.202× / 0.908× (mixed) | 1.088× / 0.980× (mixed) | 0.905× / 1.080× (mixed) |
| [G](applications/G/workload.py) | [Code](specialists/G/specialist.py) | original / original | 95.632750 / 92.339208 | 99.514292 / 99.218625 | 84.358542 / 88.362875 | 0.961× / 0.931× (mixed) | 1.134× / 1.045× (mixed) | 1.180× / 1.123× (win) |
| [R](applications/R/workload.py) | [Code](specialists/R/specialist.py) | rounded / rounded | 57.351917 / 51.443250 | 48.783500 / 41.915000 | 43.061959 / 34.991625 | 1.176× / 1.227× (win) | 1.332× / 1.470× (win) | 1.133× / 1.198× (win) |
| [V](applications/V/workload.py) | [Code](specialists/V/specialist.py) | original / original | 57.133709 / 59.689292 | 56.927417 / 65.631458 | 56.227500 / 55.529291 | 1.004× / 0.909× (mixed) | 1.016× / 1.075× (mixed) | 1.012× / 1.182× (mixed) |
| [AA](applications/AA/workload.py) | [Code](specialists/AA/specialist.py) | original / original | 48.102584 / 40.205666 | 47.669333 / 45.440875 | 40.009000 / 41.097625 | 1.009× / 0.885× (mixed) | 1.202× / 0.978× (mixed) | 1.191× / 1.106× (win) |
| [AE](applications/AE/workload.py) | [Code](specialists/AE/specialist.py) | original / original | 90.720875 / 100.891333 | 92.268958 / 103.292292 | 64.000167 / 100.456375 | 0.983× / 0.977× (mixed) | 1.418× / 1.004× (mixed) | 1.442× / 1.028× (mixed) |
| [AM](applications/AM/workload.py) | [Code](specialists/AM/specialist.py) | original / original | 51.436041 / 50.756333 | 50.553250 / 50.581834 | 43.333708 / 44.513125 | 1.017× / 1.003× (mixed) | 1.187× / 1.140× (win) | 1.167× / 1.136× (win) |
| [AN](applications/AN/workload.py) | [Code](specialists/AN/specialist.py) | original / original | 54.124000 / 49.202291 | 51.052083 / 48.511292 | 42.605542 / 40.727458 | 1.060× / 1.014× (mixed) | 1.270× / 1.208× (win) | 1.198× / 1.191× (win) |
| [AS](applications/AS/workload.py) | [Code](specialists/AS/specialist.py) | original / original | 57.711000 / 62.674208 | 57.196625 / 57.778417 | 50.734292 / 58.074292 | 1.009× / 1.085× (mixed) | 1.138× / 1.079× (mixed) | 1.127× / 0.995× (mixed) |
| [AY](applications/AY/workload.py) | [Code](specialists/AY/specialist.py) | original / original | 85.980834 / 70.887417 | 88.106792 / 74.687709 | 76.495334 / 66.500917 | 0.976× / 0.949× (mixed) | 1.124× / 1.066× (mixed) | 1.152× / 1.123× (win) |
| [BD](applications/BD/workload.py) | [Code](specialists/BD/specialist.py) | original / original | 75.061833 / 73.752250 | 71.206709 / 77.300334 | 58.291500 / 55.550083 | 1.054× / 0.954× (mixed) | 1.288× / 1.328× (win) | 1.222× / 1.392× (win) |
| [BH](applications/BH/workload.py) | [Code](specialists/BH/specialist.py) | original / rounded | 59.843000 / 54.840833 | 75.956666 / 47.558458 | 52.284375 / 40.163458 | 0.788× / 1.153× (mixed) | 1.145× / 1.365× (win) | 1.453× / 1.184× (win) |
| [BJ](applications/BJ/workload.py) | [Code](specialists/BJ/specialist.py) | original / original | 121.026083 / 137.387417 | 114.865584 / 129.930375 | 106.002583 / 108.819042 | 1.054× / 1.057× (mixed) | 1.142× / 1.263× (win) | 1.084× / 1.194× (mixed) |
| [BO](applications/BO/workload.py) | [Code](specialists/BO/specialist.py) | original / original | 57.933500 / 59.398042 | 53.239125 / 61.111417 | 54.944917 / 54.578084 | 1.088× / 0.972× (mixed) | 1.054× / 1.088× (mixed) | 0.969× / 1.120× (mixed) |
| [BP](applications/BP/workload.py) | [Code](specialists/BP/specialist.py) | original / original | 46.758291 / 47.088792 | 48.147375 / 48.909542 | 36.644708 / 40.210333 | 0.971× / 0.963× (mixed) | 1.276× / 1.171× (win) | 1.314× / 1.216× (win) |
| [BQ](applications/BQ/workload.py) | [Code](specialists/BQ/specialist.py) | original / original | 52.024209 / 62.991041 | 59.910750 / 58.175875 | 47.698708 / 50.251625 | 0.868× / 1.083× (mixed) | 1.091× / 1.254× (mixed) | 1.256× / 1.158× (win) |
| [BT](applications/BT/workload.py) | [Code](specialists/BT/specialist.py) | original / original | 63.910667 / 57.965167 | 62.754833 / 56.216583 | 57.953583 / 53.060291 | 1.018× / 1.031× (mixed) | 1.103× / 1.092× (mixed) | 1.083× / 1.059× (mixed) |
| [BU](applications/BU/workload.py) | [Code](specialists/BU/specialist.py) | original / original | 49.257917 / 121.324292 | 52.608125 / 81.952750 | 44.169666 / 60.036625 | 0.936× / 1.480× (mixed) | 1.115× / 2.021× (win) | 1.191× / 1.365× (win) |
| [BW](applications/BW/workload.py) | [Code](specialists/BW/specialist.py) | original / original | 50.857792 / 70.861583 | 60.099666 / 71.170333 | 50.686041 / 53.528125 | 0.846× / 0.996× (mixed) | 1.003× / 1.324× (mixed) | 1.186× / 1.330× (win) |
| [BY](applications/BY/workload.py) | [Code](specialists/BY/specialist.py) | original / original | 75.254166 / 76.190291 | 77.398959 / 69.937375 | 65.447083 / 66.539125 | 0.972× / 1.089× (mixed) | 1.150× / 1.145× (win) | 1.183× / 1.051× (mixed) |
| [CI](applications/CI/workload.py) | [Code](specialists/CI/specialist.py) | original / original | 76.723459 / 59.589791 | 68.796125 / 75.679000 | 54.224000 / 54.483250 | 1.115× / 0.787× (mixed) | 1.415× / 1.094× (mixed) | 1.269× / 1.389× (win) |
| [CJ](applications/CJ/workload.py) | [Code](specialists/CJ/specialist.py) | original / original | 67.928250 / 64.649667 | 64.273167 / 248.017291 | 45.432625 / 45.905750 | 1.057× / 0.261× (mixed) | 1.495× / 1.408× (win) | 1.415× / 5.403× (win) |
| [CO](applications/CO/workload.py) | [Code](specialists/CO/specialist.py) | original / original | 45.657542 / 51.642541 | 47.114541 / 46.696167 | 40.022500 / 46.944166 | 0.969× / 1.106× (mixed) | 1.141× / 1.100× (win) | 1.177× / 0.995× (mixed) |
| [CR](applications/CR/workload.py) | [Code](specialists/CR/specialist.py) | original / original | 59.458333 / 48.912167 | 62.853625 / 48.558375 | 44.235500 / 38.490583 | 0.946× / 1.007× (mixed) | 1.344× / 1.271× (win) | 1.421× / 1.262× (win) |

### In memory at 64

| Task | Specialist | Route | O ms | W ms | S ms | O/W | O/S | W/S |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](applications/D/workload.py) | [Code](specialists/D/specialist.py) | original / original | 0.003083 / 0.002375 | 0.163125 / 0.168333 | 0.003833 / 0.002333 | 0.019× / 0.014× (loss) | 0.804× / 1.018× (mixed) | 42.558× / 72.153× (win) |
| [G](applications/G/workload.py) | [Code](specialists/G/specialist.py) | original / original | 0.014916 / 0.016875 | 0.257041 / 0.295916 | 0.011667 / 0.014083 | 0.058× / 0.057× (loss) | 1.278× / 1.198× (win) | 22.031× / 21.012× (win) |
| [R](applications/R/workload.py) | [Code](specialists/R/specialist.py) | original / original | 0.003375 / 0.003125 | 0.216791 / 0.225459 | 0.000583 / 0.000584 | 0.016× / 0.014× (loss) | 5.789× / 5.351× (win) | 371.854× / 386.060× (win) |
| [V](applications/V/workload.py) | [Code](specialists/V/specialist.py) | original / original | 0.003125 / 0.002208 | 0.164417 / 0.167709 | 0.003333 / 0.003042 | 0.019× / 0.013× (loss) | 0.938× / 0.726× (mixed) | 49.330× / 55.131× (win) |
| [AA](applications/AA/workload.py) | [Code](specialists/AA/specialist.py) | original / original | 0.000459 / 0.000500 | 0.001458 / 0.001500 | 0.000375 / 0.000459 | 0.315× / 0.333× (loss) | 1.224× / 1.089× (mixed) | 3.888× / 3.268× (win) |
| [AE](applications/AE/workload.py) | [Code](specialists/AE/specialist.py) | original / original | 0.006792 / 0.006750 | 0.007917 / 0.007667 | 0.012958 / 0.012250 | 0.858× / 0.880× (loss) | 0.524× / 0.551× (loss) | 0.611× / 0.626× (loss) |
| [AM](applications/AM/workload.py) | [Code](specialists/AM/specialist.py) | original / original | 0.001875 / 0.001208 | 0.144792 / 0.154625 | 0.001292 / 0.001208 | 0.013× / 0.008× (loss) | 1.451× / 1.000× (mixed) | 112.068× / 128.001× (win) |
| [AN](applications/AN/workload.py) | [Code](specialists/AN/specialist.py) | original / original | 0.003250 / 0.002333 | 0.178541 / 0.171917 | 0.000917 / 0.000708 | 0.018× / 0.014× (loss) | 3.544× / 3.295× (win) | 194.701× / 242.821× (win) |
| [AS](applications/AS/workload.py) | [Code](specialists/AS/specialist.py) | original / original | 0.012458 / 0.010667 | 0.254750 / 0.264500 | 0.007125 / 0.007667 | 0.049× / 0.040× (loss) | 1.748× / 1.391× (win) | 35.754× / 34.499× (win) |
| [AY](applications/AY/workload.py) | [Code](specialists/AY/specialist.py) | original / original | 0.004958 / 0.004875 | 0.212250 / 0.206292 | 0.007417 / 0.005209 | 0.023× / 0.024× (loss) | 0.668× / 0.936× (mixed) | 28.617× / 39.603× (win) |
| [BD](applications/BD/workload.py) | [Code](specialists/BD/specialist.py) | original / original | 0.005167 / 0.005875 | 0.170750 / 0.179042 | 0.008625 / 0.009167 | 0.030× / 0.033× (loss) | 0.599× / 0.641× (loss) | 19.797× / 19.531× (win) |
| [BH](applications/BH/workload.py) | [Code](specialists/BH/specialist.py) | original / original | 0.005375 / 0.003416 | 0.251416 / 0.273167 | 0.000958 / 0.000667 | 0.021× / 0.013× (loss) | 5.611× / 5.121× (win) | 262.438× / 409.546× (win) |
| [BJ](applications/BJ/workload.py) | [Code](specialists/BJ/specialist.py) | original / original | 0.009167 / 0.007500 | 0.216333 / 0.182833 | 0.009541 / 0.007166 | 0.042× / 0.041× (loss) | 0.961× / 1.047× (mixed) | 22.674× / 25.514× (win) |
| [BO](applications/BO/workload.py) | [Code](specialists/BO/specialist.py) | original / original | 0.003916 / 0.003958 | 0.005167 / 0.005167 | 0.005375 / 0.005125 | 0.758× / 0.766× (loss) | 0.729× / 0.772× (loss) | 0.961× / 1.008× (mixed) |
| [BP](applications/BP/workload.py) | [Code](specialists/BP/specialist.py) | original / original | 0.003209 / 0.002459 | 0.142708 / 0.144625 | 0.001125 / 0.000917 | 0.022× / 0.017× (loss) | 2.852× / 2.682× (win) | 126.852× / 157.715× (win) |
| [BQ](applications/BQ/workload.py) | [Code](specialists/BQ/specialist.py) | original / original | 0.002583 / 0.001250 | 0.208208 / 0.175042 | 0.002833 / 0.002000 | 0.012× / 0.007× (loss) | 0.912× / 0.625× (mixed) | 73.494× / 87.521× (win) |
| [BT](applications/BT/workload.py) | [Code](specialists/BT/specialist.py) | original / original | 0.004375 / 0.004125 | 0.198541 / 0.208667 | 0.005667 / 0.005333 | 0.022× / 0.020× (loss) | 0.772× / 0.773× (loss) | 35.035× / 39.128× (win) |
| [BU](applications/BU/workload.py) | [Code](specialists/BU/specialist.py) | original / original | 0.001750 / 0.001542 | 0.259500 / 0.278084 | 0.002833 / 0.002125 | 0.007× / 0.006× (loss) | 0.618× / 0.726× (loss) | 91.599× / 130.863× (win) |
| [BW](applications/BW/workload.py) | [Code](specialists/BW/specialist.py) | original / original | 0.002833 / 0.001375 | 0.212750 / 0.156708 | 0.002583 / 0.001209 | 0.013× / 0.009× (loss) | 1.097× / 1.137× (mixed) | 82.365× / 129.618× (win) |
| [BY](applications/BY/workload.py) | [Code](specialists/BY/specialist.py) | original / original | 0.009250 / 0.010167 | 0.220875 / 0.230708 | 0.008167 / 0.009208 | 0.042× / 0.044× (loss) | 1.133× / 1.104× (win) | 27.045× / 25.055× (win) |
| [CI](applications/CI/workload.py) | [Code](specialists/CI/specialist.py) | original / original | 0.006542 / 0.004625 | 0.281709 / 0.270083 | 0.004292 / 0.002875 | 0.023× / 0.017× (loss) | 1.524× / 1.609× (win) | 65.636× / 93.942× (win) |
| [CJ](applications/CJ/workload.py) | [Code](specialists/CJ/specialist.py) | original / original | 0.004750 / 0.004333 | 0.102792 / 0.093583 | 0.000625 / 0.000542 | 0.046× / 0.046× (loss) | 7.600× / 7.994× (win) | 164.467× / 172.662× (win) |
| [CO](applications/CO/workload.py) | [Code](specialists/CO/specialist.py) | original / original | 0.001750 / 0.001333 | 0.212000 / 0.215750 | 0.002000 / 0.001458 | 0.008× / 0.006× (loss) | 0.875× / 0.914× (mixed) | 106.000× / 147.977× (win) |
| [CR](applications/CR/workload.py) | [Code](specialists/CR/specialist.py) | original / original | 0.004834 / 0.003416 | 0.209041 / 0.215833 | 0.000709 / 0.000792 | 0.023× / 0.016× (loss) | 6.818× / 4.313× (win) | 294.839× / 272.516× (win) |

### In memory at 100,000

| Task | Specialist | Route | O ms | W ms | S ms | O/W | O/S | W/S |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](applications/D/workload.py) | [Code](specialists/D/specialist.py) | original / original | 4.567250 / 3.443458 | 4.691083 / 3.573458 | 4.333042 / 2.950667 | 0.974× / 0.964× (mixed) | 1.054× / 1.167× (mixed) | 1.083× / 1.211× (mixed) |
| [G](applications/G/workload.py) | [Code](specialists/G/specialist.py) | original / original | 25.099291 / 23.802750 | 24.714291 / 24.385291 | 18.566291 / 18.166958 | 1.016× / 0.976× (mixed) | 1.352× / 1.310× (win) | 1.331× / 1.342× (win) |
| [R](applications/R/workload.py) | [Code](specialists/R/specialist.py) | rounded / rounded | 8.967875 / 8.286708 | 0.293875 / 0.271083 | 0.000833 / 0.000791 | 30.516× / 30.569× (win) | 10765.756× / 10476.243× (win) | 352.791× / 342.709× (win) |
| [V](applications/V/workload.py) | [Code](specialists/V/specialist.py) | original / original | 5.339959 / 4.056500 | 5.585083 / 4.248833 | 3.316375 / 3.402375 | 0.956× / 0.955× (mixed) | 1.610× / 1.192× (win) | 1.684× / 1.249× (win) |
| [AA](applications/AA/workload.py) | [Code](specialists/AA/specialist.py) | original / original | 0.206125 / 0.229625 | 0.209625 / 0.217209 | 0.000375 / 0.000416 | 0.983× / 1.057× (mixed) | 549.667× / 551.983× (win) | 559.000× / 522.137× (win) |
| [AE](applications/AE/workload.py) | [Code](specialists/AE/specialist.py) | original / original | 21.864750 / 21.234375 | 21.286542 / 20.987000 | 7.927333 / 6.046584 | 1.027× / 1.012× (mixed) | 2.758× / 3.512× (win) | 2.685× / 3.471× (win) |
| [AM](applications/AM/workload.py) | [Code](specialists/AM/specialist.py) | original / original | 2.045791 / 1.661250 | 2.145542 / 1.762125 | 0.623709 / 0.746541 | 0.954× / 0.943× (mixed) | 3.280× / 2.225× (win) | 3.440× / 2.360× (win) |
| [AN](applications/AN/workload.py) | [Code](specialists/AN/specialist.py) | original / original | 6.003459 / 5.516667 | 6.394459 / 5.894917 | 0.002375 / 0.003000 | 0.939× / 0.936× (mixed) | 2527.772× / 1838.889× (win) | 2692.404× / 1964.972× (win) |
| [AS](applications/AS/workload.py) | [Code](specialists/AS/specialist.py) | original / original | 9.635583 / 6.954000 | 14.486959 / 7.414875 | 11.855083 / 7.368958 | 0.665× / 0.938× (mixed) | 0.813× / 0.944× (mixed) | 1.222× / 1.006× (mixed) |
| [AY](applications/AY/workload.py) | [Code](specialists/AY/specialist.py) | original / original | 8.740125 / 7.855417 | 9.617791 / 8.307750 | 9.270416 / 6.776166 | 0.909× / 0.946× (mixed) | 0.943× / 1.159× (mixed) | 1.037× / 1.226× (mixed) |
| [BD](applications/BD/workload.py) | [Code](specialists/BD/specialist.py) | original / original | 14.007375 / 15.834334 | 14.299417 / 16.416250 | 3.022584 / 3.972833 | 0.980× / 0.965× (mixed) | 4.634× / 3.986× (win) | 4.731× / 4.132× (win) |
| [BH](applications/BH/workload.py) | [Code](specialists/BH/specialist.py) | original / rounded | 10.560459 / 9.478333 | 11.155709 / 0.295167 | 0.002417 / 0.001125 | 0.947× / 32.112× (mixed) | 4369.242× / 8425.185× (win) | 4615.519× / 262.371× (win) |
| [BJ](applications/BJ/workload.py) | [Code](specialists/BJ/specialist.py) | original / original | 46.345708 / 35.131500 | 53.132625 / 35.258708 | 25.705000 / 25.204834 | 0.872× / 0.996× (mixed) | 1.803× / 1.394× (win) | 2.067× / 1.399× (win) |
| [BO](applications/BO/workload.py) | [Code](specialists/BO/specialist.py) | original / original | 2.790292 / 2.890834 | 2.806375 / 2.809500 | 2.393500 / 2.369500 | 0.994× / 1.029× (mixed) | 1.166× / 1.220× (win) | 1.172× / 1.186× (win) |
| [BP](applications/BP/workload.py) | [Code](specialists/BP/specialist.py) | original / original | 6.455583 / 6.052000 | 6.995167 / 6.265125 | 0.003666 / 0.001125 | 0.923× / 0.966× (mixed) | 1760.934× / 5379.556× (win) | 1908.120× / 5569.000× (win) |
| [BQ](applications/BQ/workload.py) | [Code](specialists/BQ/specialist.py) | original / original | 4.155792 / 2.208083 | 4.500791 / 2.462292 | 4.085084 / 2.226541 | 0.923× / 0.897× (mixed) | 1.017× / 0.992× (mixed) | 1.102× / 1.106× (win) |
| [BT](applications/BT/workload.py) | [Code](specialists/BT/specialist.py) | original / original | 7.707625 / 6.719250 | 7.940834 / 6.925208 | 6.179750 / 4.395791 | 0.971× / 0.970× (mixed) | 1.247× / 1.529× (win) | 1.285× / 1.575× (win) |
| [BU](applications/BU/workload.py) | [Code](specialists/BU/specialist.py) | original / original | 0.338750 / 0.292334 | 0.621000 / 0.593166 | 0.287625 / 0.247791 | 0.545× / 0.493× (loss) | 1.178× / 1.180× (win) | 2.159× / 2.394× (win) |
| [BW](applications/BW/workload.py) | [Code](specialists/BW/specialist.py) | original / original | 3.747458 / 1.621041 | 4.024500 / 1.863167 | 2.147166 / 1.253542 | 0.931× / 0.870× (mixed) | 1.745× / 1.293× (win) | 1.874× / 1.486× (win) |
| [BY](applications/BY/workload.py) | [Code](specialists/BY/specialist.py) | original / original | 8.981917 / 8.912083 | 9.457500 / 9.282125 | 6.353459 / 6.122458 | 0.950× / 0.960× (mixed) | 1.414× / 1.456× (win) | 1.489× / 1.516× (win) |
| [CI](applications/CI/workload.py) | [Code](specialists/CI/specialist.py) | original / original | 9.394625 / 9.498542 | 9.666250 / 9.242042 | 3.791584 / 3.667500 | 0.972× / 1.028× (mixed) | 2.478× / 2.590× (win) | 2.549× / 2.520× (win) |
| [CJ](applications/CJ/workload.py) | [Code](specialists/CJ/specialist.py) | original / original | 22.508708 / 21.613834 | 22.993709 / 21.776959 | 0.002458 / 0.002000 | 0.979× / 0.993× (mixed) | 9157.326× / 10806.917× (win) | 9354.642× / 10888.479× (win) |
| [CO](applications/CO/workload.py) | [Code](specialists/CO/specialist.py) | original / original | 3.753667 / 2.447708 | 3.989084 / 2.617334 | 0.007459 / 0.002375 | 0.941× / 0.935× (mixed) | 503.240× / 1030.614× (win) | 534.801× / 1102.035× (win) |
| [CR](applications/CR/workload.py) | [Code](specialists/CR/specialist.py) | original / original | 9.747375 / 7.914667 | 10.135375 / 8.667375 | 0.002333 / 0.001000 | 0.962× / 0.913× (mixed) | 4178.043× / 7914.667× (win) | 4344.353× / 8667.375× (win) |
