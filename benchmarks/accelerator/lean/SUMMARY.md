# Why the faster calculation finished later

A catalogue has 131,072 distinct rows and only 128 product labels to clean. On CPython 3.13.18, LeanNative took a median of 20.91 ms to compute the answers. Blocks took 25.23 ms. Measured from launch, Blocks had the full result in 93.29 ms. LeanNative needed 126.32 ms. The extra setup and cleanup cost more than the calculation saved.

## What each program did

Every line has a label, a tab and a unique record ID. The [first function](worker.py) extracts the label. The second normalizes Unicode, folds letter case and collapses extra spaces. Two rows with different IDs can reuse the same cleaned label. Every method must return a tuple of strings in the original order.

Direct runs both functions on every row. Keys uses a dictionary to clean each distinct label once. File loads the earlier portable Python helper. Zip checks and reads the portable wheel, a Python package archive.

[Blocks](../../../examples/blocks/BLOCKS.md) is a standalone Python file with no imports of its own. It works in blocks of up to 4,096 rows. In a full block it checks the first 129 positions for reuse. If those labels are all new, it can skip further lookups in that block. This saves bookkeeping on unique data. Late repeats can go unnoticed. Sharing assumes pure functions and immutable answers that can safely be reused.

Native and [LeanNative](../../../examples/lean-native/lean_native_from_wheel.py) run the same compiled code. Both require a trusted launcher and the exact 0.21.0 wheel for that interpreter. LeanNative verifies the archive and three decoded files against fixed SHA-256 hashes. It loads the two Python modules in memory and writes just the extension to a private directory. Native extracts all three files.

## 392 launches in fresh processes

The [plan](PLAN.md) paired seven methods on 28 inputs per build on one arm64 Mac. Each case used seven seeds and balanced the order of methods. Shared has 16 labels at 256 rows and 128 at 131,072 rows. Unique has a different label on every row. All answer digests matched. These are median times from launch in milliseconds.

| CPython | Rows | Labels | Direct | Keys | File | Zip | Native | Blocks | LeanNative |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | 38.51 | 46.36 | 47.48 | 50.44 | 94.16 | 42.38 | 78.44 |
| 3.13.18 | 256 | Shared | 41.20 | 41.59 | 40.70 | 50.07 | 96.21 | 46.46 | 80.40 |
| 3.13.18 | 131072 | Unique | 164.62 | 179.10 | 179.10 | 192.34 | 222.12 | 165.58 | 204.67 |
| 3.13.18 | 131072 | Shared | 158.35 | 92.27 | 101.68 | 110.84 | 132.31 | 93.29 | 126.32 |
| 3.15.3 | 256 | Unique | 38.50 | 36.22 | 43.79 | 46.78 | 89.39 | 43.12 | 75.01 |
| 3.15.3 | 256 | Shared | 36.95 | 38.47 | 38.85 | 45.61 | 96.20 | 38.06 | 72.15 |
| 3.15.3 | 131072 | Unique | 158.67 | 178.39 | 185.63 | 188.12 | 216.20 | 163.65 | 193.99 |
| 3.15.3 | 131072 | Shared | 154.50 | 91.00 | 94.66 | 100.21 | 140.12 | 93.65 | 125.39 |

Both new helpers beat Direct on all 14 large Shared jobs. On those jobs, Keys had the best median on both builds and beat Blocks in 11 of those 14 pairs. Direct had the lowest median on large Unique inputs. Direct also had lower medians than both new helpers at 256 rows.

LeanNative beat Native on 53 of 56 launches. Median setup plus cleanup fell from 55.00 to 36.25 ms for large Shared jobs on CPython 3.13. Blocks beat File on 39 launches and LeanNative on all 56. The [measurements](RESULTS.md) include paired losses and component medians.

The clock includes starting Python, reading the file, loading code, all wheel checks, computing the tuple and required cleanup. Files were already local. Only wheel launchers verified hashes on the clock. No installation was needed. Validation and shutdown came later. Operating system caches may have been warm. Twenty inputs came from the [earlier study](../no-install/PLAN.md). A useful next test would vary label counts on a second machine to find when setup pays for itself.
