# BytePair package and archive

Each run uses one build of identical C source. Times per scan are medians of eight balanced trial totals divided by their iteration count. The first warmup is excluded. Both native configurations use built-ins below 2 KiB. Equal targets count LF twice in the answer. The package uses one built-in count for that case and the archive uses two.

## Buffer comparisons

Each cell shows archive / package and the change in ns per scan (package minus archive). Above 1× means a quicker package call. A positive change means extra time. Distinct targets are LF and the = sign. Prefix tests exclude a 4 KiB tail of unused storage.

| Python | Targets | Input | 512 B | 2 KiB | 4 KiB | 64 KiB | 1 MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| CPython 3.13.18 | distinct | bytes full | 0.970× (+26) | 0.997× (+3) | 0.991× (+11) | 1.000× (+0) | 0.999× (+21) |
| CPython 3.13.18 | distinct | bytes prefix | 0.967× (+32) | 0.991× (+10) | 0.977× (+28) | 0.997× (+8) | 1.002× (-47) |
| CPython 3.13.18 | distinct | bytearray full | 0.972× (+25) | 0.894× (+159) | 0.899× (+140) | 0.950× (+126) | 0.990× (+219) |
| CPython 3.13.18 | distinct | bytearray prefix | 0.972× (+27) | 0.918× (+109) | 0.922× (+106) | 0.960× (+100) | 1.000× (+5) |
| CPython 3.13.18 | equal | bytes full | 1.716× (-365) | 1.004× (-5) | 0.993× (+9) | 0.961× (+94) | 0.984× (+354) |
| CPython 3.13.18 | equal | bytes prefix | 1.736× (-398) | 0.998× (+2) | 0.978× (+26) | 0.997× (+6) | 1.000× (-5) |
| CPython 3.13.18 | equal | bytearray full | 1.722× (-367) | 0.906× (+129) | 0.925× (+102) | 0.960× (+103) | 0.999× (+21) |
| CPython 3.13.18 | equal | bytearray prefix | 1.712× (-395) | 0.931× (+90) | 0.947× (+77) | 0.961× (+100) | 1.053× (-1,162) |
| CPython 3.15.3 | distinct | bytes full | 0.948× (+28) | 0.989× (+12) | 0.993× (+8) | 0.990× (+25) | 1.000× (+10) |
| CPython 3.15.3 | distinct | bytes prefix | 0.981× (+11) | 0.989× (+12) | 0.989× (+13) | 0.974× (+63) | 0.951× (+1,140) |
| CPython 3.15.3 | distinct | bytearray full | 0.975× (+14) | 0.928× (+91) | 0.937× (+82) | 0.985× (+40) | 0.937× (+1,448) |
| CPython 3.15.3 | distinct | bytearray prefix | 0.966× (+19) | 0.948× (+67) | 0.931× (+92) | 0.960× (+100) | 0.974× (+599) |
| CPython 3.15.3 | equal | bytes full | 1.641× (-197) | 0.989× (+12) | 0.991× (+10) | 0.996× (+10) | 1.674× (-16,802) |
| CPython 3.15.3 | equal | bytes prefix | 1.598× (-214) | 0.994× (+6) | 1.003× (-3) | 0.994× (+15) | 0.946× (+1,219) |
| CPython 3.15.3 | equal | bytearray full | 1.632× (-205) | 0.929× (+90) | 0.929× (+92) | 0.960× (+99) | 1.001× (-16) |
| CPython 3.15.3 | equal | bytearray prefix | 1.564× (-195) | 0.924× (+98) | 0.934× (+86) | 0.962× (+95) | 1.030× (-703) |

## Controls

For each buffer group, the range covers the smallest and largest ratios of the named method to package native. Parentheses show cases where package native had a lower median than that method. Direct counts once for equal targets. Builtin uses the package without a library.

| Python | Targets | Length | Direct / package | Builtin / package | Archive / package |
|---|---:|---:|---:|---:|---:|
| CPython 3.13.18 | distinct | 512 B | 0.798–0.859× (0/4) | 0.982–0.994× (0/4) | 0.967–0.972× (0/4) |
| CPython 3.13.18 | distinct | ≥2 KiB | 2.272–72.163× (16/16) | 2.379–72.166× (16/16) | 0.894–1.002× (1/16) |
| CPython 3.13.18 | equal | 512 B | 0.690–0.757× (0/4) | 0.969–0.983× (0/4) | 1.712–1.736× (4/4) |
| CPython 3.13.18 | equal | ≥2 KiB | 1.147–36.649× (16/16) | 1.263–36.746× (16/16) | 0.906–1.053× (3/16) |
| CPython 3.15.3 | distinct | 512 B | 0.768–0.802× (0/4) | 0.958–1.015× (1/4) | 0.948–0.981× (0/4) |
| CPython 3.15.3 | distinct | ≥2 KiB | 1.099–32.429× (16/16) | 1.197–32.433× (16/16) | 0.928–1.000× (0/16) |
| CPython 3.15.3 | equal | 512 B | 0.604–0.680× (0/4) | 0.964–0.975× (0/4) | 1.564–1.641× (4/4) |
| CPython 3.15.3 | equal | ≥2 KiB | 0.547–18.745× (12/16) | 0.641–21.982× (12/16) | 0.924–1.674× (4/16) |

## Primed file reads

Median milliseconds per open, read and close of 4,195,683 bytes with 64 KiB blocks. Each configuration uses the same file.

| Python | Targets | Direct | Builtin | Archive | Package | Archive / package | Direct / package |
|---|---:|---:|---:|---:|---:|---:|---:|
| CPython 3.13.18 | distinct | 6.402 | 6.413 | 0.337 | 0.339 | 0.995× | 18.875× |
| CPython 3.13.18 | equal | 3.198 | 3.225 | 0.327 | 0.335 | 0.975× | 9.548× |
| CPython 3.15.3 | distinct | 3.165 | 3.216 | 0.363 | 0.368 | 0.988× | 8.612× |
| CPython 3.15.3 | equal | 1.569 | 1.570 | 0.334 | 0.344 | 0.972× | 4.563× |

## Setup

Single observations in ms outside the trials. Load measures the first explicit CDLL open after importing ctypes. Per-target constructor observations are recorded separately. See the [plan](PLAN.md) for scope and limits.

| Python | OS | Machine | Compiler | Backend | Build | Load |
|---|---:|---:|---:|---:|---:|---:|
| CPython 3.13.18 | Darwin | arm64 | Apple Clang 21.0.0 | neon | 131.051 | 67.864 |
| CPython 3.15.3 | Darwin | arm64 | Apple Clang 21.0.0 | neon | 142.207 | 23.873 |

Constructor observations in µs with the library already open. The fixed call order can favor later bindings.

| Python | Targets | Builtin | Archive | Package |
|---|---:|---:|---:|---:|
| CPython 3.13.18 | distinct | 2.38 | 165.17 | 87.25 |
| CPython 3.13.18 | equal | 0.92 | 74.67 | 69.75 |
| CPython 3.15.3 | distinct | 2.33 | 175.33 | 80.67 |
| CPython 3.15.3 | equal | 0.75 | 70.58 | 70.50 |
