# Fresh-process dashboard export

Each child reads the same 75,250-byte prepared file once. Every pass creates four fresh writers or layouts and writes 64 full JSON lines. Median elapsed milliseconds include process startup, imports, input, conversion, output and shutdown. Each cell uses 8 scored process runs after one excluded warmup. Filesystem caches can be warm.

JSON and layout receive valid values. Package calls the checked writer through the speedups package with its eager imports. Native imports the prebuilt extension directly and checks every call. The package's optional loader is outside this comparison.

| CPython | Passes | Output bytes | JSON | Layout | Package | Native | Direct / native | Package / native | Native wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 | 1 | 233,585 | 47.795 | 50.128 | 90.980 | 45.710 | 1.046× | 1.990× | 5/8 |
| 3.13.18 | 32 | 7,474,720 | 119.862 | 84.000 | 135.463 | 60.980 | 1.377× | 2.221× | 8/8 |
| 3.15.3 | 1 | 233,585 | 41.297 | 45.726 | 85.676 | 40.272 | 1.025× | 2.127× | 5/8 |
| 3.15.3 | 32 | 7,474,720 | 95.120 | 68.484 | 117.358 | 51.836 | 1.321× | 2.264× | 8/8 |

Direct selects the lower median of JSON and layout once per row. Wins count strictly faster native runs against that fixed control in matched rounds. Ratios above 1× favor native.

## One-time observations

Build is one call to the local extension builder. First import covers only the direct extension import in a separate fresh interpreter with JSON loaded. Each measured process pays its own imports. See the [plan](PLAN.md) for scope.

| CPython | OS | Machine | Build ms | First import µs |
|---|---:|---:|---:|---:|
| 3.13.18 | Darwin | arm64 | 211.908 | 26902.1 |
| 3.15.3 | Darwin | arm64 | 192.688 | 26755.0 |
