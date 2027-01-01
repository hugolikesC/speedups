# The first call on an existing Python loop

[Plan](PLAN.md) · [Initial wrapper](initial/loops.py) · [Analysis](initial/_loop_plan.py) · [Tests](check.py) · [Measurements](measurements) · [Timing driver](time_call.py)

The initial wrapper chose shortcuts for 23 of 24 independent functions at the two larger sizes. In a running interpreter the ordinary functions took 24.86× and 23.03× as long on the large mix, including the time to analyse each function. Starting a new process for each request changed those ratios to 1.83× through 3.03×.

Every result includes [the descending loop](transfer/AY/workload.py) that used the original function. Rewriting its iteration from the high end produced a constant above the coefficient limit. Small jobs also used the plain functions after the wrapper inspected them. This preserves the calculation while adding overhead.

## Launch through exit

Each ratio is the ordinary time divided by the accelerated time, using sums of per-job medians. A recommendation for a size requires 1.10× in all four comparisons.

| Size | Empty first | Empty second | Prepared first | Prepared second | Meets rule |
| --- | ---: | ---: | ---: | ---: | --- |
| small | 0.876× | 0.886× | 0.911× | 0.928× | No |
| medium | 1.092× | 1.044× | 1.395× | 1.283× | No |
| large | 1.998× | 1.834× | 3.030× | 2.758× | Yes |

## Full results

The small mix uses eight iterations or a 3 × 4 grid. Medium uses 200,000 or a 640 × 480 grid. Large uses one million or 1,600 × 1,200. Each includes six functions per shape. The in-memory first call includes reading the source and creating a wrapper, with library modules already available in the interpreter. Wrapped calls reuse that analysis. Neither reuses answers.

Times are the mean of 24 per-job medians, each over three trials. Individual wins, ties and losses compare those medians. A ratio below one means a slowdown. The worst ratio is the lowest across the 24 functions. No job is dropped.

| Pass | Setting | Size | Method | Plain ms | Method ms | Ratio | Wins / ties / losses | Worst | Shortcuts |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | call | small | first | 0.00102 | 0.45669 | 0.002× | 0 / 0 / 24 | 0.001× | 0 |
| 1 | call | small | wrapped | 0.00102 | 0.00321 | 0.318× | 0 / 0 / 24 | 0.233× | 0 |
| 1 | call | medium | first | 27.28284 | 1.83867 | 14.838× | 23 / 0 / 1 | 0.958× | 23 |
| 1 | call | medium | wrapped | 27.28284 | 1.16886 | 23.341× | 23 / 0 / 1 | 0.977× | 23 |
| 1 | call | large | first | 152.10218 | 6.11886 | 24.858× | 23 / 0 / 1 | 0.967× | 23 |
| 1 | call | large | wrapped | 152.10218 | 5.45770 | 27.869× | 23 / 0 / 1 | 0.967× | 23 |
| 1 | empty | small | first | 96.29880 | 109.97123 | 0.876× | 0 / 0 / 24 | 0.731× | 0 |
| 1 | empty | medium | first | 128.58312 | 117.74997 | 1.092× | 19 / 0 / 5 | 0.825× | 23 |
| 1 | empty | large | first | 256.12988 | 128.17102 | 1.998× | 23 / 0 / 1 | 0.727× | 23 |
| 1 | prepared | small | first | 44.77672 | 49.15069 | 0.911× | 2 / 0 / 22 | 0.803× | 0 |
| 1 | prepared | medium | first | 77.20678 | 55.36129 | 1.395× | 24 / 0 / 0 | 1.099× | 23 |
| 1 | prepared | large | first | 198.34970 | 65.46419 | 3.030× | 23 / 0 / 1 | 0.979× | 23 |
| 2 | call | small | first | 0.00085 | 0.44242 | 0.002× | 0 / 0 / 24 | 0.001× | 0 |
| 2 | call | small | wrapped | 0.00085 | 0.00291 | 0.292× | 0 / 0 / 24 | 0.219× | 0 |
| 2 | call | medium | first | 21.16064 | 1.50442 | 14.066× | 23 / 0 / 1 | 0.934× | 23 |
| 2 | call | medium | wrapped | 21.16064 | 0.95211 | 22.225× | 23 / 0 / 1 | 0.996× | 23 |
| 2 | call | large | first | 118.55418 | 5.14796 | 23.029× | 24 / 0 / 0 | 1.030× | 23 |
| 2 | call | large | wrapped | 118.55418 | 4.64682 | 25.513× | 24 / 0 / 0 | 1.003× | 23 |
| 2 | empty | small | first | 114.34081 | 129.01334 | 0.886× | 4 / 0 / 20 | 0.487× | 0 |
| 2 | empty | medium | first | 126.49794 | 121.14973 | 1.044× | 14 / 0 / 10 | 0.873× | 23 |
| 2 | empty | large | first | 221.54745 | 120.80576 | 1.834× | 23 / 0 / 1 | 0.957× | 23 |
| 2 | prepared | small | first | 44.74886 | 48.21783 | 0.928× | 4 / 0 / 20 | 0.769× | 0 |
| 2 | prepared | medium | first | 67.72027 | 52.79128 | 1.283× | 23 / 0 / 1 | 0.823× | 23 |
| 2 | prepared | large | first | 172.57282 | 62.57729 | 2.758× | 23 / 0 / 1 | 0.918× | 23 |

## Checks and timing boundaries

There were 1,296 in-memory calls and 1,728 fresh interpreter runs. The latter include imports, identical JSON parameters, reading the workload file, producing an answer and process exit. Only the accelerated command imported the accelerator. Input generation, installation and output verification were outside the clock. The same Apple Silicon Mac ran both passes. Operating system caches could remain warm. The orders of jobs and methods were reversed within each setting.

Pass one used CPython 3.13.18. Pass two used 3.15.3. These are purpose-written examples of the supported families. An unselected collection of Python programs can have a different acceptance rate.

From this directory run the following in a trusted checkout. The first two commands check the functions and the saved data. The last two collect new measurements in a temporary folder.

~~~sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
"$PY313" -IBS -bb time_call.py --turn 1 --dest "$work/first.jsonl"
"$PY315" -IBS -bb time_call.py --turn 2 --dest "$work/second.jsonl"
~~~
