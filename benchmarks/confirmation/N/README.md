# Offline media batches

`cases(seed)` returns a list of four `(name, operation, make_items, key)` tuples. Each factory reproduces the same ordered values for an integer seed using a local random generator. Each call creates new input objects, including equal strings, byte buffers and pixel tuples. The operations are pure and their results are immutable.

| Name | Operation | Reuse key |
|---|---|---|
| `n-cues` | Convert 4,096 strictly increasing subtitle timestamps to integer milliseconds at 25 frames per second. | Whole timestamp. Every input and answer is distinct. |
| `n-thumbnails` | Read dimensions from 1,280 generated grayscale frames. | Whole byte buffer. The operation reads only the header. |
| `n-captions` | Lay out 6,144 caption records from wide and narrow masters and their review copies. | Text and column limit. Track and frame numbers do not affect wrapping. |
| `n-palette` | Map 1,152 pixels from a 48 by 24 preview to a 12-color palette. | Full RGB tuple. Flat color bars and a gradient share the image. |

For example, run the ordinary direct operation on every batch.

```python
from cases import cases

for name, operation, make_items, key in cases(0):
    rows = make_items()
    answers = [operation(row) for row in rows]
    print(name, len(answers))
```

Inputs follow narrow formats. The thumbnail reader expects exactly the generated P5 layout. Caption strings use fixed-width ASCII characters and single spaces. A caption returns one line if possible, otherwise two lines with the least squared unused space. Ties favor the earlier break. An impossible layout returns `None`, which can be reused. The palette uses squared RGB distance with the first ink winning a tie.

## Check and measure

Use Python 3.10 or newer with the standard library.

```sh
python3 -B check.py
python3 -B check.py --seed 0 --measure
```

The check verifies fresh batches, independent reference answers and equality under direct execution and dictionary reuse. The second command emits JSON with raw nanoseconds. It times both references on separately created inputs. Reusing previously hashed byte buffers would change the thumbnail experiment.

[Results and interpretation](SUMMARY.md) include the boundaries of the comparison. [Recorded samples](measurements.json) contain nine durations per reference and 18 separate factory durations per case.
