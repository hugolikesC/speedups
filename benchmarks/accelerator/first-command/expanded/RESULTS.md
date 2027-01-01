# Packet 1.2 from process launch through exit

[Protocol](PLAN.md) · [Use the command](RELEASE.md) · [Reproduce the comparison](README.md) · [Runner](launch.py) · [Recorded launches](measurements) · [Typed arithmetic](../boundaries/RESULTS.md)

With 24 different million-term schedules, the Python function took 3.94× to 7.07× as long as Packet from launch through exit. On 24 grids of 100,000 × 120,000 it took 3.77× to 7.07× as long. Both versions used arithmetic shortcuts. A small Go command that shares Packet’s arithmetic took 0.82× to 1.20× as long across the six sizes. Most of the distinction between the native program and Python may come from startup.

On existing requests, 2 of the four comparisons were more than 5% slower in Packet 1.2 than 1.1. Each comparison covers the same 24 inputs in both programs. These timings do not measure an already-running interpreter.

## First answer on new operations

A ratio above one favors Packet 1.2. The rule for an advantage requires at least 1.10× in both passes with both bytecode settings. Repeated runs of the native binaries share these labels for timing order only. Neither Go command uses Python bytecode.

| Operation | Size | Control | Empty first | Empty second | Prepared first | Prepared second | Meets rule |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| grid | 3 × 4 | Small Go command | 0.961× | 1.062× | 1.004× | 0.966× | No |
| grid | 3 × 4 | Python function | 7.063× | 6.513× | 4.395× | 3.916× | Yes |
| grid | 3 × 4 | Column sum | 6.985× | 6.657× | 4.472× | 3.969× | Yes |
| grid | 3 × 4 | Python loop | 7.117× | 6.433× | 4.374× | 3.943× | Yes |
| grid | 640 × 480 | Small Go command | 1.009× | 0.959× | 1.012× | 0.950× | No |
| grid | 640 × 480 | Python function | 7.051× | 6.284× | 4.240× | 4.018× | Yes |
| grid | 640 × 480 | Column sum | 7.052× | 6.284× | 4.120× | 3.974× | Yes |
| grid | 640 × 480 | Python loop | 8.544× | 6.765× | 5.343× | 4.476× | Yes |
| grid | 100,000 × 120,000 | Small Go command | 0.984× | 0.816× | 0.969× | 1.008× | No |
| grid | 100,000 × 120,000 | Python function | 7.074× | 5.816× | 4.233× | 3.766× | Yes |
| grid | 100,000 × 120,000 | Column sum | 20.771× | 16.684× | 18.258× | 16.064× | Yes |
| paired | 8 | Small Go command | 1.044× | 1.067× | 0.950× | 1.040× | No |
| paired | 8 | Python function | 7.090× | 7.730× | 4.395× | 4.571× | Yes |
| paired | 8 | Python loop | 6.698× | 7.784× | 4.281× | 4.317× | Yes |
| paired | 200,000 | Small Go command | 0.973× | 1.038× | 0.951× | 0.889× | No |
| paired | 200,000 | Python function | 6.556× | 7.667× | 4.723× | 3.932× | Yes |
| paired | 200,000 | Python loop | 8.705× | 10.690× | 8.327× | 7.396× | Yes |
| paired | 1,000,000 | Small Go command | 1.100× | 1.199× | 1.013× | 0.986× | No |
| paired | 1,000,000 | Python function | 6.881× | 7.073× | 4.126× | 3.938× | Yes |
| paired | 1,000,000 | Python loop | 22.635× | 20.833× | 20.891× | 19.668× | Yes |

## Cost for previous commands

The change is Packet 1.2 time divided by Packet 1.1 time, minus one. A positive change means a slowdown. The flag reports increases over 5%.

| Input | Pass | Packet 1.1 ms | Packet 1.2 ms | Change | Flag | Wins / ties / losses for 1.2 |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| One request | 1 | 10.495 | 11.813 | +12.56% | Yes | 17 / 0 / 7 |
| One request | 2 | 9.403 | 9.315 | -0.93% | No | 13 / 0 / 11 |
| 32 mixed requests | 1 | 11.921 | 10.466 | -12.21% | No | 17 / 0 / 7 |
| 32 mixed requests | 2 | 9.970 | 10.866 | +8.98% | Yes | 19 / 0 / 5 |

## How to read the times

Each request was sent on standard input. The clock started before creating the process and stopped after receiving all output and collecting the exit status. The full response was checked against the expected bytes. The two Python comparisons used the original numeric JSON. Packet also had to read its command and an empty expression. The small Go program read bare JSON with its operation on the command line. The original six operations received identical JSON lines in both Packet versions.

These 8,064 fresh launches were recorded on one Apple Silicon Mac. CPython 3.13.18 was used in pass one and 3.15.3 in pass two. The second pass reversed the input order and the shuffled launch order within each job. Shortcuts were compared with ordinary Python loops and, for grids, a column sum. The twelve-billion-point loop was omitted. Installation, input generation, time waiting for work and output verification were outside the clock. Files could remain in memory. This was a test of repeated fresh processes, with no background server or saved answers.

Each timing cell below is the arithmetic mean of 24 per-input medians in milliseconds. Each median uses three launches. Ratios use summed medians. Individual wins, ties and losses compare those medians for each input. The final column gives the lowest and highest individual ratios. Short runs can vary with system load, so retain the slower results when choosing a command.

## Grid details

| Size | Bytecode | Pass | Control | Control ms | Packet ms | Ratio | Wins / ties / losses | Individual range |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 3 × 4 | empty | 1 | Small Go command | 12.601 | 13.116 | 0.961× | 11 / 0 / 13 | 0.521× to 1.394× |
| 3 × 4 | empty | 2 | Small Go command | 14.683 | 13.821 | 1.062× | 16 / 0 / 8 | 0.802× to 1.323× |
| 3 × 4 | prepared | 1 | Small Go command | 9.666 | 9.631 | 1.004× | 14 / 0 / 10 | 0.749× to 1.264× |
| 3 × 4 | prepared | 2 | Small Go command | 9.982 | 10.329 | 0.966× | 11 / 0 / 13 | 0.696× to 1.256× |
| 3 × 4 | empty | 1 | Python function | 92.636 | 13.116 | 7.063× | 24 / 0 / 0 | 4.598× to 11.323× |
| 3 × 4 | empty | 2 | Python function | 90.019 | 13.821 | 6.513× | 24 / 0 / 0 | 4.711× to 9.906× |
| 3 × 4 | prepared | 1 | Python function | 42.327 | 9.631 | 4.395× | 24 / 0 / 0 | 3.739× to 5.809× |
| 3 × 4 | prepared | 2 | Python function | 40.447 | 10.329 | 3.916× | 24 / 0 / 0 | 2.914× to 5.363× |
| 3 × 4 | empty | 1 | Column sum | 91.619 | 13.116 | 6.985× | 24 / 0 / 0 | 4.376× to 11.030× |
| 3 × 4 | empty | 2 | Column sum | 92.002 | 13.821 | 6.657× | 24 / 0 / 0 | 4.672× to 12.890× |
| 3 × 4 | prepared | 1 | Column sum | 43.066 | 9.631 | 4.472× | 24 / 0 / 0 | 3.185× to 6.515× |
| 3 × 4 | prepared | 2 | Column sum | 40.997 | 10.329 | 3.969× | 24 / 0 / 0 | 2.962× to 7.287× |
| 3 × 4 | empty | 1 | Python loop | 93.339 | 13.116 | 7.117× | 24 / 0 / 0 | 4.440× to 10.716× |
| 3 × 4 | empty | 2 | Python loop | 88.913 | 13.821 | 6.433× | 24 / 0 / 0 | 4.407× to 12.838× |
| 3 × 4 | prepared | 1 | Python loop | 42.125 | 9.631 | 4.374× | 24 / 0 / 0 | 3.404× to 5.396× |
| 3 × 4 | prepared | 2 | Python loop | 40.723 | 10.329 | 3.943× | 24 / 0 / 0 | 2.829× to 6.140× |
| 640 × 480 | empty | 1 | Small Go command | 13.345 | 13.223 | 1.009× | 10 / 0 / 14 | 0.700× to 1.789× |
| 640 × 480 | empty | 2 | Small Go command | 13.744 | 14.334 | 0.959× | 11 / 0 / 13 | 0.675× to 1.452× |
| 640 × 480 | prepared | 1 | Small Go command | 10.850 | 10.719 | 1.012× | 8 / 0 / 16 | 0.671× to 2.135× |
| 640 × 480 | prepared | 2 | Small Go command | 10.371 | 10.922 | 0.950× | 12 / 0 / 12 | 0.501× to 1.404× |
| 640 × 480 | empty | 1 | Python function | 93.240 | 13.223 | 7.051× | 24 / 0 / 0 | 5.163× to 10.930× |
| 640 × 480 | empty | 2 | Python function | 90.079 | 14.334 | 6.284× | 24 / 0 / 0 | 4.812× to 10.816× |
| 640 × 480 | prepared | 1 | Python function | 45.449 | 10.719 | 4.240× | 24 / 0 / 0 | 2.717× to 5.134× |
| 640 × 480 | prepared | 2 | Python function | 43.885 | 10.922 | 4.018× | 24 / 0 / 0 | 2.674× to 5.843× |
| 640 × 480 | empty | 1 | Column sum | 93.247 | 13.223 | 7.052× | 24 / 0 / 0 | 4.661× to 18.836× |
| 640 × 480 | empty | 2 | Column sum | 90.071 | 14.334 | 6.284× | 24 / 0 / 0 | 4.622× to 14.019× |
| 640 × 480 | prepared | 1 | Column sum | 44.160 | 10.719 | 4.120× | 24 / 0 / 0 | 2.882× to 4.984× |
| 640 × 480 | prepared | 2 | Column sum | 43.408 | 10.922 | 3.974× | 24 / 0 / 0 | 2.761× to 5.518× |
| 640 × 480 | empty | 1 | Python loop | 112.981 | 13.223 | 8.544× | 24 / 0 / 0 | 5.553× to 12.634× |
| 640 × 480 | empty | 2 | Python loop | 96.967 | 14.334 | 6.765× | 24 / 0 / 0 | 4.674× to 12.464× |
| 640 × 480 | prepared | 1 | Python loop | 57.273 | 10.719 | 5.343× | 24 / 0 / 0 | 3.120× to 12.061× |
| 640 × 480 | prepared | 2 | Python loop | 48.883 | 10.922 | 4.476× | 24 / 0 / 0 | 3.166× to 6.552× |
| 100,000 × 120,000 | empty | 1 | Small Go command | 12.826 | 13.037 | 0.984× | 13 / 0 / 11 | 0.517× to 1.419× |
| 100,000 × 120,000 | empty | 2 | Small Go command | 12.902 | 15.812 | 0.816× | 6 / 0 / 18 | 0.436× to 1.401× |
| 100,000 × 120,000 | prepared | 1 | Small Go command | 12.930 | 13.345 | 0.969× | 13 / 0 / 11 | 0.535× to 1.740× |
| 100,000 × 120,000 | prepared | 2 | Small Go command | 13.276 | 13.169 | 1.008× | 11 / 0 / 13 | 0.467× to 2.271× |
| 100,000 × 120,000 | empty | 1 | Python function | 92.216 | 13.037 | 7.074× | 24 / 0 / 0 | 4.490× to 10.534× |
| 100,000 × 120,000 | empty | 2 | Python function | 91.967 | 15.812 | 5.816× | 24 / 0 / 0 | 4.200× to 11.716× |
| 100,000 × 120,000 | prepared | 1 | Python function | 56.487 | 13.345 | 4.233× | 24 / 0 / 0 | 2.417× to 7.848× |
| 100,000 × 120,000 | prepared | 2 | Python function | 49.594 | 13.169 | 3.766× | 24 / 0 / 0 | 2.551× to 6.856× |
| 100,000 × 120,000 | empty | 1 | Column sum | 270.782 | 13.037 | 20.771× | 24 / 0 / 0 | 12.362× to 38.122× |
| 100,000 × 120,000 | empty | 2 | Column sum | 263.817 | 15.812 | 16.684× | 24 / 0 / 0 | 11.321× to 39.013× |
| 100,000 × 120,000 | prepared | 1 | Column sum | 243.646 | 13.345 | 18.258× | 24 / 0 / 0 | 8.534× to 28.239× |
| 100,000 × 120,000 | prepared | 2 | Column sum | 211.546 | 13.169 | 16.064× | 24 / 0 / 0 | 10.325× to 27.138× |

## Paired schedule details

| Size | Bytecode | Pass | Control | Control ms | Packet ms | Ratio | Wins / ties / losses | Individual range |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 8 | empty | 1 | Small Go command | 12.939 | 12.389 | 1.044× | 12 / 0 / 12 | 0.785× to 1.909× |
| 8 | empty | 2 | Small Go command | 13.456 | 12.614 | 1.067× | 11 / 0 / 13 | 0.716× to 2.290× |
| 8 | prepared | 1 | Small Go command | 9.780 | 10.299 | 0.950× | 10 / 0 / 14 | 0.563× to 1.450× |
| 8 | prepared | 2 | Small Go command | 10.135 | 9.749 | 1.040× | 16 / 0 / 8 | 0.623× to 1.625× |
| 8 | empty | 1 | Python function | 87.844 | 12.389 | 7.090× | 24 / 0 / 0 | 4.815× to 11.428× |
| 8 | empty | 2 | Python function | 97.510 | 12.614 | 7.730× | 24 / 0 / 0 | 4.149× to 11.272× |
| 8 | prepared | 1 | Python function | 45.261 | 10.299 | 4.395× | 24 / 0 / 0 | 3.350× to 5.023× |
| 8 | prepared | 2 | Python function | 44.562 | 9.749 | 4.571× | 24 / 0 / 0 | 2.393× to 8.442× |
| 8 | empty | 1 | Python loop | 82.979 | 12.389 | 6.698× | 24 / 0 / 0 | 4.537× to 11.111× |
| 8 | empty | 2 | Python loop | 98.192 | 12.614 | 7.784× | 24 / 0 / 0 | 4.537× to 21.008× |
| 8 | prepared | 1 | Python loop | 44.091 | 10.299 | 4.281× | 24 / 0 / 0 | 3.253× to 5.386× |
| 8 | prepared | 2 | Python loop | 42.090 | 9.749 | 4.317× | 24 / 0 / 0 | 2.665× to 6.916× |
| 200,000 | empty | 1 | Small Go command | 13.729 | 14.108 | 0.973× | 11 / 0 / 13 | 0.693× to 1.732× |
| 200,000 | empty | 2 | Small Go command | 12.502 | 12.038 | 1.038× | 14 / 0 / 10 | 0.552× to 1.669× |
| 200,000 | prepared | 1 | Small Go command | 10.876 | 11.431 | 0.951× | 10 / 0 / 14 | 0.558× to 1.438× |
| 200,000 | prepared | 2 | Small Go command | 9.686 | 10.901 | 0.889× | 6 / 0 / 18 | 0.661× to 1.508× |
| 200,000 | empty | 1 | Python function | 92.482 | 14.108 | 6.556× | 24 / 0 / 0 | 4.337× to 9.562× |
| 200,000 | empty | 2 | Python function | 92.297 | 12.038 | 7.667× | 24 / 0 / 0 | 4.601× to 11.655× |
| 200,000 | prepared | 1 | Python function | 53.988 | 11.431 | 4.723× | 24 / 0 / 0 | 2.581× to 8.839× |
| 200,000 | prepared | 2 | Python function | 42.862 | 10.901 | 3.932× | 24 / 0 / 0 | 2.574× to 5.800× |
| 200,000 | empty | 1 | Python loop | 122.800 | 14.108 | 8.705× | 24 / 0 / 0 | 4.896× to 14.906× |
| 200,000 | empty | 2 | Python loop | 128.688 | 12.038 | 10.690× | 24 / 0 / 0 | 6.988× to 17.805× |
| 200,000 | prepared | 1 | Python loop | 95.187 | 11.431 | 8.327× | 24 / 0 / 0 | 5.682× to 14.781× |
| 200,000 | prepared | 2 | Python loop | 80.627 | 10.901 | 7.396× | 24 / 0 / 0 | 4.823× to 10.602× |
| 1,000,000 | empty | 1 | Small Go command | 15.852 | 14.410 | 1.100× | 9 / 0 / 15 | 0.538× to 3.806× |
| 1,000,000 | empty | 2 | Small Go command | 17.186 | 14.338 | 1.199× | 11 / 0 / 13 | 0.706× to 3.555× |
| 1,000,000 | prepared | 1 | Small Go command | 12.562 | 12.403 | 1.013× | 12 / 0 / 12 | 0.509× to 1.610× |
| 1,000,000 | prepared | 2 | Small Go command | 12.644 | 12.829 | 0.986× | 10 / 0 / 14 | 0.672× to 1.473× |
| 1,000,000 | empty | 1 | Python function | 99.159 | 14.410 | 6.881× | 24 / 0 / 0 | 5.044× to 11.788× |
| 1,000,000 | empty | 2 | Python function | 101.407 | 14.338 | 7.073× | 24 / 0 / 0 | 4.523× to 12.230× |
| 1,000,000 | prepared | 1 | Python function | 51.175 | 12.403 | 4.126× | 24 / 0 / 0 | 2.282× to 7.255× |
| 1,000,000 | prepared | 2 | Python function | 50.518 | 12.829 | 3.938× | 24 / 0 / 0 | 2.373× to 6.280× |
| 1,000,000 | empty | 1 | Python loop | 326.170 | 14.410 | 22.635× | 24 / 0 / 0 | 12.019× to 45.490× |
| 1,000,000 | empty | 2 | Python loop | 298.703 | 14.338 | 20.833× | 24 / 0 / 0 | 13.824× to 39.826× |
| 1,000,000 | prepared | 1 | Python loop | 259.112 | 12.403 | 20.891× | 24 / 0 / 0 | 11.048× to 37.585× |
| 1,000,000 | prepared | 2 | Python loop | 252.318 | 12.829 | 19.668× | 24 / 0 / 0 | 12.325× to 37.971× |
