# File reuse and a smaller loader

Each [fresh worker](PLAN.md) produces the complete supplier basket output. The clock spans process creation through exit. All native workers in one interpreter use byte-identical prebuilt code. Copy uses a newly written file per trial. Stable uses the same file across trials. All workers start in fresh directories without package bytecode. Staging, compilation and verification are outside timing. Operating system caches may be warm. The trial cannot isolate the underlying operating system and filesystem costs.

Original uses the [build and load helper](../../../../../speedups/fastqueries.py). Prebuilt uses [only the loader](../../../../../speedups/prebuilt.py). Direct imports from a trusted directory. Plain recomputes the basket. Checked and Trusted use the Python package. Each of 216 launches per interpreter is checked, including one excluded warmup for every method and length. Times in ms are medians over eight scored rounds.

| CPython | Updates | plain | checked | trusted | original-copy | original-stable | prebuilt-copy | prebuilt-stable | direct-stable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](py313.json) | 2 | 35.629 | 35.165 | 38.443 | 75.320 | 46.766 | 64.517 | 35.823 | 33.646 |
| [3.13.18](py313.json) | 256 | 40.362 | 40.903 | 40.677 | 74.477 | 49.749 | 65.763 | 39.644 | 36.555 |
| [3.13.18](py313.json) | 4,096 | 96.552 | 96.180 | 73.571 | 86.375 | 61.771 | 82.294 | 50.856 | 51.336 |
| [3.15.3](py315.json) | 2 | 29.230 | 33.732 | 33.402 | 67.662 | 46.725 | 59.191 | 34.821 | 31.320 |
| [3.15.3](py315.json) | 256 | 35.393 | 37.477 | 36.351 | 75.403 | 50.644 | 62.006 | 36.898 | 34.473 |
| [3.15.3](py315.json) | 4,096 | 82.056 | 87.090 | 59.227 | 81.739 | 52.450 | 67.775 | 51.949 | 38.213 |

## Matched differences

The primary comparison holds a stable file path fixed and changes only the package helper. Ratios above one and positive milliseconds saved favor the Method column. Wins count matched rounds. The original-copy to prebuilt-stable comparison changes both factors.

| CPython | Updates | Compare | Method | Ratio | Saved ms | Wins |
|---|---:|---:|---:|---:|---:|---:|
| [3.13.18](py313.json) | 2 | original-stable | prebuilt-stable | 1.305× | +10.943 | 7/8 |
| [3.13.18](py313.json) | 2 | original-copy | original-stable | 1.611× | +28.554 | 8/8 |
| [3.13.18](py313.json) | 2 | prebuilt-copy | prebuilt-stable | 1.801× | +28.694 | 8/8 |
| [3.13.18](py313.json) | 2 | original-copy | prebuilt-stable | 2.103× | +39.496 | 8/8 |
| [3.13.18](py313.json) | 2 | prebuilt-stable | direct-stable | 1.065× | +2.178 | 8/8 |
| [3.13.18](py313.json) | 2 | checked | prebuilt-stable | 0.982× | -0.658 | 5/8 |
| [3.13.18](py313.json) | 2 | trusted | prebuilt-stable | 1.073× | +2.619 | 4/8 |
| [3.13.18](py313.json) | 2 | plain | prebuilt-stable | 0.995× | -0.195 | 3/8 |
| [3.13.18](py313.json) | 256 | original-stable | prebuilt-stable | 1.255× | +10.106 | 7/8 |
| [3.13.18](py313.json) | 256 | original-copy | original-stable | 1.497× | +24.728 | 8/8 |
| [3.13.18](py313.json) | 256 | prebuilt-copy | prebuilt-stable | 1.659× | +26.119 | 8/8 |
| [3.13.18](py313.json) | 256 | original-copy | prebuilt-stable | 1.879× | +34.834 | 8/8 |
| [3.13.18](py313.json) | 256 | prebuilt-stable | direct-stable | 1.084× | +3.089 | 6/8 |
| [3.13.18](py313.json) | 256 | checked | prebuilt-stable | 1.032× | +1.259 | 4/8 |
| [3.13.18](py313.json) | 256 | trusted | prebuilt-stable | 1.026× | +1.033 | 5/8 |
| [3.13.18](py313.json) | 256 | plain | prebuilt-stable | 1.018× | +0.718 | 2/8 |
| [3.13.18](py313.json) | 4,096 | original-stable | prebuilt-stable | 1.215× | +10.915 | 6/8 |
| [3.13.18](py313.json) | 4,096 | original-copy | original-stable | 1.398× | +24.604 | 8/8 |
| [3.13.18](py313.json) | 4,096 | prebuilt-copy | prebuilt-stable | 1.618× | +31.438 | 8/8 |
| [3.13.18](py313.json) | 4,096 | original-copy | prebuilt-stable | 1.698× | +35.519 | 8/8 |
| [3.13.18](py313.json) | 4,096 | prebuilt-stable | direct-stable | 0.991× | -0.480 | 5/8 |
| [3.13.18](py313.json) | 4,096 | checked | prebuilt-stable | 1.891× | +45.324 | 8/8 |
| [3.13.18](py313.json) | 4,096 | trusted | prebuilt-stable | 1.447× | +22.715 | 8/8 |
| [3.13.18](py313.json) | 4,096 | plain | prebuilt-stable | 1.899× | +45.696 | 8/8 |
| [3.15.3](py315.json) | 2 | original-stable | prebuilt-stable | 1.342× | +11.904 | 8/8 |
| [3.15.3](py315.json) | 2 | original-copy | original-stable | 1.448× | +20.937 | 8/8 |
| [3.15.3](py315.json) | 2 | prebuilt-copy | prebuilt-stable | 1.700× | +24.370 | 8/8 |
| [3.15.3](py315.json) | 2 | original-copy | prebuilt-stable | 1.943× | +32.841 | 8/8 |
| [3.15.3](py315.json) | 2 | prebuilt-stable | direct-stable | 1.112× | +3.501 | 8/8 |
| [3.15.3](py315.json) | 2 | checked | prebuilt-stable | 0.969× | -1.089 | 3/8 |
| [3.15.3](py315.json) | 2 | trusted | prebuilt-stable | 0.959× | -1.419 | 3/8 |
| [3.15.3](py315.json) | 2 | plain | prebuilt-stable | 0.839× | -5.591 | 1/8 |
| [3.15.3](py315.json) | 256 | original-stable | prebuilt-stable | 1.373× | +13.746 | 7/8 |
| [3.15.3](py315.json) | 256 | original-copy | original-stable | 1.489× | +24.759 | 8/8 |
| [3.15.3](py315.json) | 256 | prebuilt-copy | prebuilt-stable | 1.680× | +25.108 | 8/8 |
| [3.15.3](py315.json) | 256 | original-copy | prebuilt-stable | 2.044× | +38.505 | 8/8 |
| [3.15.3](py315.json) | 256 | prebuilt-stable | direct-stable | 1.070× | +2.425 | 7/8 |
| [3.15.3](py315.json) | 256 | checked | prebuilt-stable | 1.016× | +0.579 | 2/8 |
| [3.15.3](py315.json) | 256 | trusted | prebuilt-stable | 0.985× | -0.548 | 4/8 |
| [3.15.3](py315.json) | 256 | plain | prebuilt-stable | 0.959× | -1.505 | 3/8 |
| [3.15.3](py315.json) | 4,096 | original-stable | prebuilt-stable | 1.010× | +0.501 | 6/8 |
| [3.15.3](py315.json) | 4,096 | original-copy | original-stable | 1.558× | +29.289 | 8/8 |
| [3.15.3](py315.json) | 4,096 | prebuilt-copy | prebuilt-stable | 1.305× | +15.826 | 6/8 |
| [3.15.3](py315.json) | 4,096 | original-copy | prebuilt-stable | 1.573× | +29.790 | 6/8 |
| [3.15.3](py315.json) | 4,096 | prebuilt-stable | direct-stable | 1.359× | +13.735 | 6/8 |
| [3.15.3](py315.json) | 4,096 | checked | prebuilt-stable | 1.676× | +35.142 | 7/8 |
| [3.15.3](py315.json) | 4,096 | trusted | prebuilt-stable | 1.140× | +7.278 | 6/8 |
| [3.15.3](py315.json) | 4,096 | plain | prebuilt-stable | 1.580× | +30.108 | 7/8 |
