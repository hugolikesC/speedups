# Repeated complete-document rankings

This study tests the [package class](../../../../docs/words.md) and the existing [prototype](../README.md) on the 58 versions of a public project file. The [plan](PLAN.md) defines the timing boundary, ordered comparisons and repeatability rule.

Run from this directory in a trusted source checkout. Use a regular CPython build with Python 3.10 or later for correctness checks.

~~~sh
python3 -I -B -S -bb test_study.py
python3 -I -B -S study.py --check
~~~

### Collect a fresh series

Use a separate copy without process recordings. Preserve the [source manifest](sources.json). Each step checks the full replies, and refuses to replace an existing output. Use regular GIL CPython 3.13 and 3.15 with garbage collection enabled.

~~~sh
set -e
export PYTHONHASHSEED=280173
for i in 1 2 3 4 5 6 7 8
do
    if [ $((i % 2)) = 1 ]
    then
        python3.13 -B -S study.py --measure "$i"
        python3.15 -B -S study.py --measure "$i"
    else
        python3.15 -B -S study.py --measure "$i"
        python3.13 -B -S study.py --measure "$i"
    fi
done
~~~

### Check recordings

~~~sh
python3 -B -S study.py --replay
python3 -B -S study.py --report
~~~

The replay executes every method on the full sequence without timing it. Both modes check the input, identities, schedules, runtime labels and saved samples. Replay cannot establish what elapsed times were actually observed. These reruns measure variation on a single file and host.
