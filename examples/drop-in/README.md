# Two portable maps in one file

Place [speedups_first.py](speedups_first.py) beside your Python script. It needs Python 3.10 or later and imports nothing. No installer, compiler or wheel is needed.

~~~python
from speedups_first import map_once, map_stages

labels = ("Blue", "RED", "Blue") * 40
assert map_once(str.casefold, labels) == ("blue", "red", "blue") * 40

def family(label):
    return label.partition("/")[0]

events = ("sea blue/01", "sky/02", "sea blue/03")
assert map_stages(family, str.title, events) == ("Sea Blue", "Sky", "Sea Blue")
~~~

Use `map_once` for one transformation. Use `map_stages` when different records can share the second step. Both accept a plain tuple and return a tuple in input order. Functions must be pure, independent of identity and produce immutable results. Equal plain integers, strings or bytes of the same type may share work within a call. A callback's `StopIteration` becomes `RuntimeError`.

## Verify or regenerate

The 5,636-byte file has SHA-256 `ebcac1b1d2274bd11a6b1be4e7e809292860903e333aecdecbd3ebd527f0f1f5`. From the repository root, check the published copy, run the isolated tests or generate a new file at an unused path.

~~~sh
python -I -B -S tools/export_first.py --check examples/drop-in/speedups_first.py
python -I -B -S tools/test_export_first.py
python -I -B -S tools/export_first.py --out speedups_first.py
~~~

The functions and their private helper come byte for byte from [speedups-lab 0.21.0 at revision 31494d2](https://github.com/hugolikesC/speedups/blob/31494d26b5f4394cef64af07afc89eb3b41cfd9e/speedups/first.py). That revision contains no repository license file or package license declaration.
