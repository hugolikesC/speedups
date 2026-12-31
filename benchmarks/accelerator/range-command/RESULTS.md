# Nested sums from launch to exit

[Plan](DESIGN.md) · [Selection](SCREEN.md) · [Verification](audit.py) · [Pass one](measurements/commands-1.jsonl) · [Pass two](measurements/commands-2.jsonl) · [Cross-checks](measurements/probes.jsonl)

On 96 reserved jobs the installed Python solver took 4.379× and 3.879× the time of the selected Go command in total. The command finished sooner on 96 and 96 jobs. On the short tests the direct Python loop took 4.218× and 3.988× as long. On the large tests the direct loop took 15.957× and 11.290× as long.

A uses AY directly. The general Go control B uses R and took 0.959× and 0.957× as long on the full reserved group. X is a different compiled shortcut written for each familiar example. It shares a test binary with B. P runs the portable [0.26.0 package](https://github.com/hugolikesC/speedups/releases/tag/v0.26.0). D applies a literal Python loop written for the problem. It is omitted at the largest horizon.

Short means an outer stop of four. Middle and large reach at least 25,000 and 2.5 million terms. Trillion means an outer stop of 10¹². Both general commands parse the formula and parameters. D and X already know the formula and only read parameters. The number of requested terms gives no measured speed for a loop we did not run.

All 8,160 launches returned the expected result. The passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac with the same native executables. Each job ran in five shuffled blocks. The second pass reversed both orders. Times include launching a new process, loading prepared data, computing, capturing output and exiting. Installation, builds, preparing the files and result checks are outside the timer. The operating system may cache files. Cross-language comparisons include interpreter startup and other implementation differences.

## Ratios by size

A ratio greater than one favors A. Divide the sum of the rival’s job medians by the sum for A on the same inputs. Low and high give the extreme individual ratios. Each scale has 24 inputs.

| Pass | Set | Size | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | Short | P | 260.003 | 1154.038 | 4.439× | 24 | 0 | 0 | 3.178× | 6.220× |
| 1 | Reserved | Short | D | 260.003 | 1096.718 | 4.218× | 24 | 0 | 0 | 2.921× | 5.607× |
| 1 | Reserved | Short | B | 260.003 | 247.741 | 0.953× | 8 | 0 | 16 | 0.634× | 1.250× |
| 1 | Reserved | Middle | P | 246.796 | 1129.496 | 4.577× | 24 | 0 | 0 | 3.285× | 5.233× |
| 1 | Reserved | Middle | D | 246.796 | 1131.989 | 4.587× | 24 | 0 | 0 | 3.305× | 5.280× |
| 1 | Reserved | Middle | B | 246.796 | 243.030 | 0.985× | 10 | 0 | 14 | 0.605× | 1.277× |
| 1 | Reserved | Large | P | 317.847 | 1281.383 | 4.031× | 24 | 0 | 0 | 2.187× | 6.486× |
| 1 | Reserved | Large | D | 317.847 | 5071.835 | 15.957× | 24 | 0 | 0 | 8.014× | 25.555× |
| 1 | Reserved | Large | B | 317.847 | 306.973 | 0.966× | 8 | 0 | 16 | 0.639× | 1.870× |
| 1 | Reserved | Trillion | P | 244.683 | 1117.903 | 4.569× | 24 | 0 | 0 | 3.619× | 5.340× |
| 1 | Reserved | Trillion | B | 244.683 | 227.459 | 0.930× | 8 | 0 | 16 | 0.731× | 1.088× |
| 1 | Familiar | Short | P | 243.085 | 1142.984 | 4.702× | 24 | 0 | 0 | 3.827× | 5.768× |
| 1 | Familiar | Short | D | 243.085 | 1097.309 | 4.514× | 24 | 0 | 0 | 3.423× | 5.617× |
| 1 | Familiar | Short | B | 243.085 | 239.226 | 0.984× | 10 | 0 | 14 | 0.748× | 1.304× |
| 1 | Familiar | Short | X | 243.085 | 225.016 | 0.926× | 5 | 0 | 19 | 0.642× | 1.364× |
| 1 | Familiar | Middle | P | 235.203 | 1136.508 | 4.832× | 24 | 0 | 0 | 3.657× | 5.851× |
| 1 | Familiar | Middle | D | 235.203 | 1127.189 | 4.792× | 24 | 0 | 0 | 3.718× | 5.778× |
| 1 | Familiar | Middle | B | 235.203 | 225.184 | 0.957× | 10 | 0 | 14 | 0.754× | 1.197× |
| 1 | Familiar | Middle | X | 235.203 | 213.994 | 0.910× | 7 | 0 | 17 | 0.712× | 1.068× |
| 1 | Familiar | Large | P | 325.649 | 1331.917 | 4.090× | 24 | 0 | 0 | 3.267× | 5.865× |
| 1 | Familiar | Large | D | 325.649 | 6854.032 | 21.047× | 24 | 0 | 0 | 13.492× | 33.617× |
| 1 | Familiar | Large | B | 325.649 | 288.793 | 0.887× | 7 | 0 | 17 | 0.565× | 1.569× |
| 1 | Familiar | Large | X | 325.649 | 275.674 | 0.847× | 7 | 0 | 17 | 0.540× | 1.262× |
| 1 | Familiar | Trillion | P | 249.306 | 1166.583 | 4.679× | 24 | 0 | 0 | 3.589× | 5.587× |
| 1 | Familiar | Trillion | B | 249.306 | 234.656 | 0.941× | 7 | 0 | 17 | 0.615× | 1.350× |
| 1 | Familiar | Trillion | X | 249.306 | 222.456 | 0.892× | 5 | 0 | 19 | 0.672× | 1.186× |
| 2 | Reserved | Short | P | 264.369 | 1039.324 | 3.931× | 24 | 0 | 0 | 2.772× | 5.425× |
| 2 | Reserved | Short | D | 264.369 | 1054.436 | 3.988× | 24 | 0 | 0 | 2.906× | 4.937× |
| 2 | Reserved | Short | B | 264.369 | 241.978 | 0.915× | 3 | 0 | 21 | 0.764× | 1.127× |
| 2 | Reserved | Middle | P | 260.781 | 1064.286 | 4.081× | 24 | 0 | 0 | 3.084× | 4.849× |
| 2 | Reserved | Middle | D | 260.781 | 1076.986 | 4.130× | 24 | 0 | 0 | 3.001× | 5.852× |
| 2 | Reserved | Middle | B | 260.781 | 246.731 | 0.946× | 5 | 0 | 19 | 0.685× | 1.209× |
| 2 | Reserved | Large | P | 345.796 | 1246.890 | 3.606× | 24 | 0 | 0 | 2.041× | 5.732× |
| 2 | Reserved | Large | D | 345.796 | 3904.119 | 11.290× | 24 | 0 | 0 | 7.055× | 16.768× |
| 2 | Reserved | Large | B | 345.796 | 350.151 | 1.013× | 12 | 0 | 12 | 0.515× | 1.909× |
| 2 | Reserved | Trillion | P | 260.211 | 1037.603 | 3.988× | 24 | 0 | 0 | 3.191× | 5.038× |
| 2 | Reserved | Trillion | B | 260.211 | 243.974 | 0.938× | 6 | 0 | 18 | 0.706× | 1.289× |
| 2 | Familiar | Short | P | 265.911 | 1058.380 | 3.980× | 24 | 0 | 0 | 3.093× | 4.943× |
| 2 | Familiar | Short | D | 265.911 | 1056.820 | 3.974× | 24 | 0 | 0 | 3.131× | 5.162× |
| 2 | Familiar | Short | B | 265.911 | 235.813 | 0.887× | 4 | 0 | 20 | 0.693× | 1.070× |
| 2 | Familiar | Short | X | 265.911 | 234.144 | 0.881× | 4 | 0 | 20 | 0.712× | 1.071× |
| 2 | Familiar | Middle | P | 263.518 | 1057.750 | 4.014× | 24 | 0 | 0 | 3.125× | 5.227× |
| 2 | Familiar | Middle | D | 263.518 | 1090.239 | 4.137× | 24 | 0 | 0 | 3.364× | 5.477× |
| 2 | Familiar | Middle | B | 263.518 | 253.407 | 0.962× | 7 | 0 | 17 | 0.594× | 1.515× |
| 2 | Familiar | Middle | X | 263.518 | 243.946 | 0.926× | 8 | 0 | 16 | 0.616× | 1.199× |
| 2 | Familiar | Large | P | 358.129 | 1163.574 | 3.249× | 24 | 0 | 0 | 2.019× | 4.642× |
| 2 | Familiar | Large | D | 358.129 | 5198.539 | 14.516× | 24 | 0 | 0 | 9.091× | 25.170× |
| 2 | Familiar | Large | B | 358.129 | 315.204 | 0.880× | 8 | 0 | 16 | 0.402× | 1.230× |
| 2 | Familiar | Large | X | 358.129 | 332.939 | 0.930× | 10 | 0 | 14 | 0.546× | 1.684× |
| 2 | Familiar | Trillion | P | 247.649 | 1064.537 | 4.299× | 24 | 0 | 0 | 3.098× | 6.274× |
| 2 | Familiar | Trillion | B | 247.649 | 241.258 | 0.974× | 8 | 0 | 16 | 0.830× | 1.272× |
| 2 | Familiar | Trillion | X | 247.649 | 233.455 | 0.943× | 6 | 0 | 18 | 0.731× | 1.174× |

## Twofold target

Require a ratio of at least two and no loss greater than 10% on either pass. The same rule applies to each rival.

| Set | Size | P | D | B | X |
| --- | ---: | --- | --- | --- | --- |
| Reserved | Short | Yes | Yes | No | — |
| Reserved | Middle | Yes | Yes | No | — |
| Reserved | Large | Yes | Yes | No | — |
| Reserved | Trillion | Yes | — | No | — |
| Familiar | Short | Yes | Yes | No | No |
| Familiar | Middle | Yes | Yes | No | No |
| Familiar | Large | Yes | Yes | No | No |
| Familiar | Trillion | Yes | — | No | No |

## Executable fingerprints

* A used SHA-256 `f580f030414137466a182a8f895aea7cc5d77d2d85b548de741cf5782511805f`.
* B and X used SHA-256 `76e85fd63531957559a550106571f1724ad9e167c0cf7a350ab9bbf4dbba5022`.

## Pass 1 medians in milliseconds

| Set | Task | Size | Outer stop | Terms | A | P | D | B | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | Short | 4 | 50 | 9.878 | 51.720 | 47.504 | 12.295 | — |
| Reserved | [G](new/G/README.md) | Short | 4 | 230 | 10.238 | 51.391 | 53.687 | 9.170 | — |
| Reserved | [R](new/R/README.md) | Short | 4 | 64 | 8.314 | 43.764 | 42.324 | 9.065 | — |
| Reserved | [V](new/V/README.md) | Short | 4 | 100 | 9.796 | 48.631 | 43.360 | 11.964 | — |
| Reserved | [AA](new/AA/README.md) | Short | 4 | 40 | 10.811 | 46.292 | 43.801 | 10.147 | — |
| Reserved | [AE](new/AE/README.md) | Short | 4 | 848 | 13.944 | 44.319 | 45.775 | 12.504 | — |
| Reserved | [AM](new/AM/README.md) | Short | 4 | 40 | 11.966 | 47.947 | 49.503 | 11.373 | — |
| Reserved | [AN](new/AN/README.md) | Short | 4 | 130 | 8.923 | 47.980 | 43.723 | 9.231 | — |
| Reserved | [AS](new/AS/README.md) | Short | 4 | 40 | 9.225 | 54.377 | 43.816 | 8.799 | — |
| Reserved | [AY](new/AY/README.md) | Short | 4 | 170 | 8.825 | 44.450 | 40.945 | 8.294 | — |
| Reserved | [BD](new/BD/README.md) | Short | 4 | 40 | 14.688 | 46.846 | 47.129 | 14.275 | — |
| Reserved | [BH](new/BH/README.md) | Short | 4 | 140 | 8.937 | 43.035 | 41.589 | 9.028 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 4 | 50 | 9.241 | 45.339 | 51.810 | 10.125 | — |
| Reserved | [BO](new/BO/README.md) | Short | 4 | 80 | 13.241 | 46.868 | 49.406 | 8.990 | — |
| Reserved | [BP](new/BP/README.md) | Short | 4 | 30 | 14.554 | 50.197 | 48.238 | 9.232 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 4 | 115 | 10.528 | 45.714 | 45.488 | 9.509 | — |
| Reserved | [BT](new/BT/README.md) | Short | 4 | 60 | 8.796 | 45.712 | 47.133 | 8.416 | — |
| Reserved | [BU](new/BU/README.md) | Short | 4 | 100 | 9.872 | 45.587 | 42.178 | 9.177 | — |
| Reserved | [BW](new/BW/README.md) | Short | 4 | 40 | 14.142 | 54.725 | 49.673 | 15.260 | — |
| Reserved | [BY](new/BY/README.md) | Short | 4 | 230 | 15.414 | 50.531 | 45.019 | 13.010 | — |
| Reserved | [CI](new/CI/README.md) | Short | 4 | 30 | 9.554 | 48.801 | 43.331 | 8.531 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 4 | 165 | 9.841 | 48.110 | 43.245 | 9.089 | — |
| Reserved | [CO](new/CO/README.md) | Short | 4 | 40 | 9.259 | 57.589 | 47.720 | 11.572 | — |
| Reserved | [CR](new/CR/README.md) | Short | 4 | 115 | 10.016 | 44.112 | 40.322 | 8.687 | — |
| Reserved | [D](new/D/README.md) | Middle | 37 | 26,714 | 10.469 | 45.364 | 49.634 | 10.508 | — |
| Reserved | [G](new/G/README.md) | Middle | 14 | 30,590 | 9.556 | 45.275 | 48.538 | 10.305 | — |
| Reserved | [R](new/R/README.md) | Middle | 30 | 27,000 | 9.457 | 43.782 | 44.778 | 9.383 | — |
| Reserved | [V](new/V/README.md) | Middle | 18 | 29,241 | 9.323 | 47.213 | 44.611 | 9.159 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 37 | 26,011 | 9.705 | 50.240 | 46.901 | 8.873 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 10 | 35,995 | 9.914 | 47.586 | 52.343 | 10.795 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 37 | 26,011 | 10.022 | 46.315 | 44.861 | 9.370 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 17 | 25,194 | 11.457 | 51.741 | 47.280 | 9.226 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 37 | 26,011 | 15.138 | 49.731 | 50.036 | 9.152 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 17 | 27,132 | 9.674 | 50.446 | 49.507 | 9.514 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 37 | 26,011 | 9.384 | 47.793 | 47.895 | 11.984 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 16 | 29,376 | 10.485 | 48.748 | 48.757 | 13.019 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 37 | 26,714 | 11.512 | 49.398 | 47.782 | 11.690 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 19 | 25,270 | 11.297 | 49.972 | 47.753 | 10.793 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 37 | 25,308 | 9.278 | 45.045 | 46.268 | 9.032 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 17 | 27,285 | 10.241 | 47.803 | 48.892 | 9.166 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 36 | 25,308 | 8.554 | 41.931 | 40.834 | 8.743 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 18 | 29,241 | 9.043 | 44.481 | 43.231 | 8.638 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 37 | 26,011 | 9.487 | 44.616 | 47.511 | 10.883 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 14 | 30,590 | 8.721 | 45.634 | 44.002 | 8.292 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 37 | 25,308 | 11.505 | 44.707 | 45.723 | 13.916 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 17 | 30,039 | 11.767 | 47.151 | 49.820 | 9.933 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 37 | 26,011 | 9.338 | 44.767 | 45.595 | 8.391 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 18 | 26,505 | 11.466 | 49.758 | 49.438 | 12.265 | — |
| Reserved | [D](new/D/README.md) | Large | 171 | 2,529,432 | 14.755 | 46.040 | 295.916 | 11.652 | — |
| Reserved | [G](new/G/README.md) | Large | 43 | 2,616,636 | 15.954 | 54.254 | 313.043 | 14.725 | — |
| Reserved | [R](new/R/README.md) | Large | 136 | 2,515,456 | 9.161 | 59.411 | 224.187 | 13.540 | — |
| Reserved | [V](new/V/README.md) | Large | 56 | 2,547,216 | 12.794 | 63.174 | 249.741 | 11.312 | — |
| Reserved | [AA](new/AA/README.md) | Large | 171 | 2,514,726 | 12.697 | 45.289 | 161.468 | 13.644 | — |
| Reserved | [AE](new/AE/README.md) | Large | 29 | 2,618,323 | 14.291 | 59.008 | 184.725 | 13.004 | — |
| Reserved | [AM](new/AM/README.md) | Large | 171 | 2,514,726 | 11.532 | 49.652 | 120.177 | 11.468 | — |
| Reserved | [AN](new/AN/README.md) | Large | 56 | 2,607,332 | 9.437 | 45.934 | 158.818 | 8.679 | — |
| Reserved | [AS](new/AS/README.md) | Large | 171 | 2,514,726 | 15.191 | 46.876 | 121.739 | 12.394 | — |
| Reserved | [AY](new/AY/README.md) | Large | 56 | 2,669,044 | 12.804 | 53.749 | 143.042 | 12.057 | — |
| Reserved | [BD](new/BD/README.md) | Large | 171 | 2,514,726 | 10.755 | 54.195 | 153.809 | 20.112 | — |
| Reserved | [BH](new/BH/README.md) | Large | 50 | 2,666,875 | 10.171 | 52.121 | 189.383 | 12.010 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 171 | 2,529,432 | 9.303 | 46.934 | 237.741 | 9.141 | — |
| Reserved | [BO](new/BO/README.md) | Large | 62 | 2,583,168 | 19.884 | 54.409 | 172.525 | 13.387 | — |
| Reserved | [BP](new/BP/README.md) | Large | 171 | 2,500,020 | 13.874 | 52.598 | 129.424 | 13.109 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 54 | 2,572,515 | 11.971 | 56.953 | 289.951 | 10.821 | — |
| Reserved | [BT](new/BT/README.md) | Large | 170 | 2,500,020 | 11.661 | 46.283 | 248.217 | 13.508 | — |
| Reserved | [BU](new/BU/README.md) | Large | 56 | 2,547,216 | 12.728 | 62.572 | 204.150 | 12.319 | — |
| Reserved | [BW](new/BW/README.md) | Large | 171 | 2,514,726 | 12.263 | 59.904 | 227.574 | 13.751 | — |
| Reserved | [BY](new/BY/README.md) | Large | 43 | 2,616,636 | 14.391 | 54.772 | 306.008 | 14.614 | — |
| Reserved | [CI](new/CI/README.md) | Large | 171 | 2,500,020 | 12.272 | 56.069 | 140.661 | 10.098 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 54 | 2,654,190 | 15.990 | 56.622 | 299.439 | 15.535 | — |
| Reserved | [CO](new/CO/README.md) | Large | 171 | 2,514,726 | 10.512 | 53.270 | 206.516 | 11.106 | — |
| Reserved | [CR](new/CR/README.md) | Large | 58 | 2,506,615 | 23.457 | 51.295 | 293.580 | 14.988 | — |
| Reserved | [D](new/D/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,001,000,000,000,000,500,000,000,000 | 9.092 | 44.098 | — | 8.689 | — |
| Reserved | [G](new/G/README.md) | Trillion | 1,000,000,000,000 | 750,000,000,000,666,666,666,666,416,666,666,666,500,000,000,000 | 8.751 | 44.371 | — | 8.941 | — |
| Reserved | [R](new/R/README.md) | Trillion | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000,000,000,000,000 | 10.503 | 46.881 | — | 9.241 | — |
| Reserved | [V](new/V/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,000,500,000,000,000,250,000,000,000,000,000,000,000 | 9.444 | 46.384 | — | 9.479 | — |
| Reserved | [AA](new/AA/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 10.041 | 45.003 | — | 8.486 | — |
| Reserved | [AE](new/AE/README.md) | Trillion | 1,000,000,000,000 | 3,749,999,999,998,666,666,666,664,916,666,666,667,000,000,000,000 | 13.471 | 48.757 | — | 9.853 | — |
| Reserved | [AM](new/AM/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 9.278 | 47.633 | — | 8.249 | — |
| Reserved | [AN](new/AN/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,000,833,333,333,334,083,333,333,333,500,000,000,000 | 11.644 | 44.827 | — | 10.023 | — |
| Reserved | [AS](new/AS/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 11.234 | 54.302 | — | 9.104 | — |
| Reserved | [AY](new/AY/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,001,166,666,666,668,416,666,666,667,500,000,000,000 | 9.384 | 45.511 | — | 9.247 | — |
| Reserved | [BD](new/BD/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 12.026 | 52.837 | — | 12.045 | — |
| Reserved | [BH](new/BH/README.md) | Trillion | 1,000,000,000,000 | 416,666,666,667,166,666,666,666,750,000,000,000,000,000,000,000 | 9.043 | 44.269 | — | 8.328 | — |
| Reserved | [BJ](new/BJ/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,001,000,000,000,000,500,000,000,000 | 9.552 | 45.056 | — | 8.799 | — |
| Reserved | [BO](new/BO/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000,000,000,000,000 | 10.920 | 46.163 | — | 11.274 | — |
| Reserved | [BP](new/BP/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,999,999,999,999,500,000,000,000 | 10.245 | 47.557 | — | 9.162 | — |
| Reserved | [BQ](new/BQ/README.md) | Trillion | 1,000,000,000,000 | 291,666,666,667,250,000,000,000,208,333,333,333,250,000,000,000 | 10.409 | 45.251 | — | 8.159 | — |
| Reserved | [BT](new/BT/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,001,500,000,000,001,000,000,000,000 | 8.751 | 45.456 | — | 8.765 | — |
| Reserved | [BU](new/BU/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,000,500,000,000,000,250,000,000,000,000,000,000,000 | 8.010 | 42.772 | — | 8.677 | — |
| Reserved | [BW](new/BW/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 12.616 | 48.673 | — | 13.628 | — |
| Reserved | [BY](new/BY/README.md) | Trillion | 1,000,000,000,000 | 750,000,000,000,666,666,666,666,416,666,666,666,500,000,000,000 | 8.795 | 44.505 | — | 8.658 | — |
| Reserved | [CI](new/CI/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,999,999,999,999,500,000,000,000 | 9.519 | 48.539 | — | 8.732 | — |
| Reserved | [CJ](new/CJ/README.md) | Trillion | 1,000,000,000,000 | 291,666,666,667,750,000,000,001,208,333,333,333,750,000,000,000 | 13.156 | 47.624 | — | 11.053 | — |
| Reserved | [CO](new/CO/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 9.544 | 44.153 | — | 8.801 | — |
| Reserved | [CR](new/CR/README.md) | Trillion | 1,000,000,000,000 | 208,333,333,334,083,333,333,334,125,000,000,000,250,000,000,000 | 9.257 | 47.285 | — | 10.067 | — |
| Familiar | [D](../range-sums/loop/D/README.md) | Short | 4 | 10 | 10.330 | 46.578 | 44.308 | 9.104 | 9.468 |
| Familiar | [G](../range-sums/loop/G/README.md) | Short | 4 | 4 | 9.470 | 44.981 | 46.123 | 9.603 | 9.346 |
| Familiar | [R](../range-sums/loop/R/README.md) | Short | 4 | 35 | 9.411 | 44.312 | 45.251 | 9.998 | 8.815 |
| Familiar | [V](../range-sums/loop/V/README.md) | Short | 4 | 6 | 11.493 | 48.444 | 46.618 | 10.678 | 8.789 |
| Familiar | [AA](../range-sums/loop/AA/README.md) | Short | 4 | 4 | 10.123 | 46.695 | 44.560 | 9.593 | 8.573 |
| Familiar | [AE](../range-sums/loop/AE/README.md) | Short | 4 | 80 | 11.354 | 50.752 | 47.909 | 9.525 | 9.535 |
| Familiar | [AM](../range-sums/loop/AM/README.md) | Short | 4 | 6 | 13.564 | 56.560 | 50.783 | 14.007 | 8.711 |
| Familiar | [AN](../range-sums/loop/AN/README.md) | Short | 4 | 64 | 9.786 | 44.948 | 42.331 | 9.472 | 8.265 |
| Familiar | [AS](../range-sums/loop/AS/README.md) | Short | 4 | 5 | 9.543 | 42.896 | 41.553 | 8.658 | 8.622 |
| Familiar | [AY](../range-sums/loop/AY/README.md) | Short | 4 | 16 | 8.530 | 43.504 | 40.713 | 8.419 | 8.368 |
| Familiar | [BD](../range-sums/loop/BD/README.md) | Short | 4 | 4 | 8.640 | 46.632 | 40.678 | 9.601 | 8.028 |
| Familiar | [BH](../range-sums/loop/BH/README.md) | Short | 4 | 100 | 9.058 | 52.249 | 49.157 | 11.797 | 10.177 |
| Familiar | [BJ](../range-sums/loop/BJ/README.md) | Short | 4 | 6 | 13.131 | 50.255 | 49.757 | 13.839 | 9.356 |
| Familiar | [BO](../range-sums/loop/BO/README.md) | Short | 4 | 30 | 8.627 | 47.044 | 43.536 | 8.549 | 9.311 |
| Familiar | [BP](../range-sums/loop/BP/README.md) | Short | 4 | 35 | 9.205 | 49.443 | 49.365 | 11.684 | 12.500 |
| Familiar | [BQ](../range-sums/loop/BQ/README.md) | Short | 4 | 14 | 10.140 | 47.652 | 46.267 | 8.991 | 9.628 |
| Familiar | [BT](../range-sums/loop/BT/README.md) | Short | 4 | 20 | 8.526 | 45.428 | 44.723 | 11.121 | 9.774 |
| Familiar | [BU](../range-sums/loop/BU/README.md) | Short | 4 | 35 | 10.007 | 43.072 | 45.568 | 8.771 | 8.473 |
| Familiar | [BW](../range-sums/loop/BW/README.md) | Short | 4 | 16 | 8.320 | 45.900 | 46.738 | 8.805 | 8.241 |
| Familiar | [BY](../range-sums/loop/BY/README.md) | Short | 4 | 30 | 8.931 | 51.283 | 48.618 | 9.330 | 12.180 |
| Familiar | [CI](../range-sums/loop/CI/README.md) | Short | 4 | 1 | 10.403 | 44.665 | 43.325 | 8.733 | 8.553 |
| Familiar | [CJ](../range-sums/loop/CJ/README.md) | Short | 4 | 10 | 9.705 | 45.873 | 44.927 | 8.616 | 8.922 |
| Familiar | [CO](../range-sums/loop/CO/README.md) | Short | 4 | 40 | 10.778 | 47.720 | 46.545 | 9.859 | 8.854 |
| Familiar | [CR](../range-sums/loop/CR/README.md) | Short | 4 | 35 | 14.009 | 56.100 | 47.957 | 10.473 | 12.525 |
| Familiar | [D](../range-sums/loop/D/README.md) | Middle | 224 | 25,200 | 8.888 | 42.400 | 45.327 | 9.059 | 9.493 |
| Familiar | [G](../range-sums/loop/G/README.md) | Middle | 55 | 26,235 | 9.565 | 45.316 | 45.185 | 9.928 | 8.975 |
| Familiar | [R](../range-sums/loop/R/README.md) | Middle | 27 | 27,405 | 9.031 | 43.237 | 45.816 | 9.303 | 8.168 |
| Familiar | [V](../range-sums/loop/V/README.md) | Middle | 225 | 25,200 | 9.355 | 49.293 | 45.301 | 8.985 | 9.384 |
| Familiar | [AA](../range-sums/loop/AA/README.md) | Middle | 55 | 26,235 | 9.137 | 48.623 | 52.800 | 9.267 | 8.935 |
| Familiar | [AE](../range-sums/loop/AE/README.md) | Middle | 17 | 27,744 | 10.059 | 48.313 | 47.434 | 8.155 | 7.968 |
| Familiar | [AM](../range-sums/loop/AM/README.md) | Middle | 225 | 25,200 | 8.794 | 44.753 | 45.477 | 8.571 | 9.147 |
| Familiar | [AN](../range-sums/loop/AN/README.md) | Middle | 30 | 27,000 | 8.451 | 48.666 | 45.008 | 9.392 | 9.015 |
| Familiar | [AS](../range-sums/loop/AS/README.md) | Middle | 29 | 27,405 | 9.790 | 45.496 | 44.385 | 8.277 | 8.927 |
| Familiar | [AY](../range-sums/loop/AY/README.md) | Middle | 159 | 25,281 | 10.430 | 49.774 | 49.459 | 8.626 | 9.430 |
| Familiar | [BD](../range-sums/loop/BD/README.md) | Middle | 55 | 26,235 | 8.744 | 51.162 | 46.208 | 9.362 | 8.538 |
| Familiar | [BH](../range-sums/loop/BH/README.md) | Middle | 18 | 29,241 | 8.150 | 44.827 | 44.415 | 8.457 | 7.893 |
| Familiar | [BJ](../range-sums/loop/BJ/README.md) | Middle | 225 | 25,200 | 13.272 | 48.537 | 49.345 | 13.770 | 9.453 |
| Familiar | [BO](../range-sums/loop/BO/README.md) | Middle | 42 | 25,585 | 10.578 | 54.889 | 54.154 | 10.981 | 10.898 |
| Familiar | [BP](../range-sums/loop/BP/README.md) | Middle | 27 | 27,405 | 11.628 | 52.094 | 46.801 | 8.770 | 8.630 |
| Familiar | [BQ](../range-sums/loop/BQ/README.md) | Middle | 223 | 25,199 | 8.506 | 40.336 | 43.563 | 7.666 | 8.352 |
| Familiar | [BT](../range-sums/loop/BT/README.md) | Middle | 53 | 26,235 | 9.333 | 41.382 | 42.025 | 8.274 | 7.772 |
| Familiar | [BU](../range-sums/loop/BU/README.md) | Middle | 27 | 27,405 | 10.968 | 48.047 | 46.380 | 10.381 | 9.180 |
| Familiar | [BW](../range-sums/loop/BW/README.md) | Middle | 159 | 25,281 | 11.502 | 47.058 | 49.528 | 8.924 | 8.294 |
| Familiar | [BY](../range-sums/loop/BY/README.md) | Middle | 42 | 25,585 | 9.331 | 44.847 | 46.042 | 9.100 | 9.401 |
| Familiar | [CI](../range-sums/loop/CI/README.md) | Middle | 30 | 27,405 | 11.748 | 50.851 | 49.327 | 10.683 | 9.778 |
| Familiar | [CJ](../range-sums/loop/CJ/README.md) | Middle | 224 | 25,200 | 9.373 | 49.372 | 46.306 | 9.028 | 8.838 |
| Familiar | [CO](../range-sums/loop/CO/README.md) | Middle | 37 | 26,011 | 9.728 | 47.786 | 50.364 | 9.645 | 8.167 |
| Familiar | [CR](../range-sums/loop/CR/README.md) | Middle | 27 | 27,405 | 8.841 | 49.449 | 46.539 | 10.580 | 9.359 |
| Familiar | [D](../range-sums/loop/D/README.md) | Large | 2,236 | 2,500,966 | 13.646 | 50.123 | 297.085 | 11.950 | 15.309 |
| Familiar | [G](../range-sums/loop/G/README.md) | Large | 248 | 2,511,496 | 13.793 | 55.647 | 239.746 | 11.240 | 10.681 |
| Familiar | [R](../range-sums/loop/R/README.md) | Large | 87 | 2,555,190 | 12.008 | 49.423 | 222.460 | 9.509 | 13.389 |
| Familiar | [V](../range-sums/loop/V/README.md) | Large | 2,237 | 2,500,966 | 14.430 | 67.706 | 229.366 | 9.281 | 9.972 |
| Familiar | [AA](../range-sums/loop/AA/README.md) | Large | 248 | 2,511,496 | 12.600 | 57.011 | 297.317 | 19.773 | 12.230 |
| Familiar | [AE](../range-sums/loop/AE/README.md) | Large | 53 | 2,629,224 | 12.459 | 51.081 | 190.805 | 10.317 | 9.448 |
| Familiar | [AM](../range-sums/loop/AM/README.md) | Large | 2,237 | 2,500,966 | 10.832 | 52.182 | 310.256 | 15.620 | 10.159 |
| Familiar | [AN](../range-sums/loop/AN/README.md) | Large | 136 | 2,515,456 | 16.697 | 60.251 | 315.120 | 9.429 | 10.916 |
| Familiar | [AS](../range-sums/loop/AS/README.md) | Large | 89 | 2,555,190 | 12.454 | 57.506 | 231.087 | 13.770 | 12.715 |
| Familiar | [AY](../range-sums/loop/AY/README.md) | Large | 1,582 | 2,502,724 | 14.995 | 50.866 | 504.085 | 13.272 | 11.725 |
| Familiar | [BD](../range-sums/loop/BD/README.md) | Large | 248 | 2,511,496 | 10.282 | 60.302 | 203.186 | 14.078 | 8.934 |
| Familiar | [BH](../range-sums/loop/BH/README.md) | Large | 56 | 2,547,216 | 15.086 | 52.230 | 271.220 | 13.436 | 10.895 |
| Familiar | [BJ](../range-sums/loop/BJ/README.md) | Large | 2,237 | 2,500,966 | 14.186 | 49.244 | 456.934 | 12.308 | 9.362 |
| Familiar | [BO](../range-sums/loop/BO/README.md) | Large | 196 | 2,529,086 | 16.335 | 60.648 | 258.952 | 11.370 | 13.051 |
| Familiar | [BP](../range-sums/loop/BP/README.md) | Large | 87 | 2,555,190 | 15.591 | 54.466 | 251.775 | 10.302 | 9.583 |
| Familiar | [BQ](../range-sums/loop/BQ/README.md) | Large | 2,235 | 2,500,965 | 13.429 | 51.126 | 286.646 | 13.512 | 15.558 |
| Familiar | [BT](../range-sums/loop/BT/README.md) | Large | 246 | 2,511,496 | 14.712 | 56.123 | 305.199 | 10.016 | 8.614 |
| Familiar | [BU](../range-sums/loop/BU/README.md) | Large | 87 | 2,555,190 | 10.982 | 54.627 | 227.208 | 8.983 | 13.855 |
| Familiar | [BW](../range-sums/loop/BW/README.md) | Large | 1,582 | 2,502,724 | 12.202 | 55.641 | 409.485 | 9.005 | 11.721 |
| Familiar | [BY](../range-sums/loop/BY/README.md) | Large | 196 | 2,529,086 | 15.894 | 55.276 | 278.708 | 12.350 | 11.625 |
| Familiar | [CI](../range-sums/loop/CI/README.md) | Large | 90 | 2,555,190 | 12.348 | 65.641 | 243.898 | 14.262 | 13.847 |
| Familiar | [CJ](../range-sums/loop/CJ/README.md) | Large | 2,236 | 2,500,966 | 14.091 | 56.264 | 252.245 | 12.763 | 11.313 |
| Familiar | [CO](../range-sums/loop/CO/README.md) | Large | 171 | 2,514,726 | 11.097 | 57.904 | 362.127 | 11.466 | 12.401 |
| Familiar | [CR](../range-sums/loop/CR/README.md) | Large | 87 | 2,555,190 | 15.499 | 50.628 | 209.122 | 10.782 | 8.370 |
| Familiar | [D](../range-sums/loop/D/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 10.539 | 48.270 | — | 10.387 | 9.514 |
| Familiar | [G](../range-sums/loop/G/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 9.532 | 48.500 | — | 8.246 | 7.206 |
| Familiar | [R](../range-sums/loop/R/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 9.588 | 44.832 | — | 9.480 | 8.944 |
| Familiar | [V](../range-sums/loop/V/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 12.415 | 47.834 | — | 9.929 | 9.297 |
| Familiar | [AA](../range-sums/loop/AA/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 9.552 | 51.617 | — | 12.899 | 11.328 |
| Familiar | [AE](../range-sums/loop/AE/README.md) | Trillion | 1,000,000,000,000 | 333,333,333,333,333,333,333,333,000,000,000,000,000,000,000,000 | 9.956 | 47.708 | — | 11.529 | 8.327 |
| Familiar | [AM](../range-sums/loop/AM/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 10.157 | 48.659 | — | 9.595 | 9.045 |
| Familiar | [AN](../range-sums/loop/AN/README.md) | Trillion | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000,000,000,000,000 | 11.602 | 50.211 | — | 8.944 | 8.967 |
| Familiar | [AS](../range-sums/loop/AS/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,583,333,333,333,291,666,666,666,750,000,000,000 | 10.084 | 48.892 | — | 10.556 | 9.136 |
| Familiar | [AY](../range-sums/loop/AY/README.md) | Trillion | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000 | 10.475 | 49.338 | — | 9.799 | 9.868 |
| Familiar | [BD](../range-sums/loop/BD/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 10.257 | 50.535 | — | 11.301 | 11.041 |
| Familiar | [BH](../range-sums/loop/BH/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,000,500,000,000,000,250,000,000,000,000,000,000,000 | 9.478 | 46.576 | — | 9.538 | 8.593 |
| Familiar | [BJ](../range-sums/loop/BJ/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 9.858 | 53.673 | — | 11.914 | 11.393 |
| Familiar | [BO](../range-sums/loop/BO/README.md) | Trillion | 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 10.101 | 51.250 | — | 9.333 | 9.976 |
| Familiar | [BP](../range-sums/loop/BP/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 10.820 | 49.237 | — | 9.473 | 10.428 |
| Familiar | [BQ](../range-sums/loop/BQ/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,001,500,000,000,000 | 8.637 | 42.502 | — | 7.991 | 8.937 |
| Familiar | [BT](../range-sums/loop/BT/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 8.953 | 44.465 | — | 7.987 | 8.045 |
| Familiar | [BU](../range-sums/loop/BU/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 10.290 | 47.061 | — | 8.994 | 7.831 |
| Familiar | [BW](../range-sums/loop/BW/README.md) | Trillion | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000 | 13.714 | 49.216 | — | 8.435 | 9.215 |
| Familiar | [BY](../range-sums/loop/BY/README.md) | Trillion | 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 8.676 | 48.468 | — | 8.271 | 8.951 |
| Familiar | [CI](../range-sums/loop/CI/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,416,666,666,667,124,999,999,999,750,000,000,000 | 11.174 | 48.799 | — | 8.833 | 8.048 |
| Familiar | [CJ](../range-sums/loop/CJ/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 11.467 | 49.132 | — | 10.267 | 9.417 |
| Familiar | [CO](../range-sums/loop/CO/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 12.470 | 52.041 | — | 11.273 | 10.414 |
| Familiar | [CR](../range-sums/loop/CR/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 9.511 | 47.769 | — | 9.679 | 8.533 |

## Pass 2 medians in milliseconds

| Set | Task | Size | Outer stop | Terms | A | P | D | B | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | Short | 4 | 50 | 10.217 | 40.811 | 41.729 | 10.052 | — |
| Reserved | [G](new/G/README.md) | Short | 4 | 230 | 10.900 | 44.000 | 44.354 | 9.361 | — |
| Reserved | [R](new/R/README.md) | Short | 4 | 64 | 10.848 | 43.918 | 44.052 | 9.641 | — |
| Reserved | [V](new/V/README.md) | Short | 4 | 100 | 12.064 | 43.744 | 43.329 | 10.818 | — |
| Reserved | [AA](new/AA/README.md) | Short | 4 | 40 | 10.318 | 43.012 | 39.007 | 9.327 | — |
| Reserved | [AE](new/AE/README.md) | Short | 4 | 848 | 8.764 | 47.541 | 43.269 | 9.213 | — |
| Reserved | [AM](new/AM/README.md) | Short | 4 | 40 | 10.056 | 41.523 | 43.285 | 9.522 | — |
| Reserved | [AN](new/AN/README.md) | Short | 4 | 130 | 9.381 | 40.278 | 45.616 | 9.342 | — |
| Reserved | [AS](new/AS/README.md) | Short | 4 | 40 | 9.872 | 47.104 | 45.656 | 8.799 | — |
| Reserved | [AY](new/AY/README.md) | Short | 4 | 170 | 15.814 | 46.358 | 45.951 | 12.079 | — |
| Reserved | [BD](new/BD/README.md) | Short | 4 | 40 | 12.101 | 41.801 | 46.837 | 11.050 | — |
| Reserved | [BH](new/BH/README.md) | Short | 4 | 140 | 11.968 | 44.959 | 40.803 | 11.424 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 4 | 50 | 11.321 | 45.404 | 41.650 | 9.989 | — |
| Reserved | [BO](new/BO/README.md) | Short | 4 | 80 | 9.413 | 41.368 | 40.685 | 9.697 | — |
| Reserved | [BP](new/BP/README.md) | Short | 4 | 30 | 9.742 | 42.266 | 42.858 | 8.839 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 4 | 115 | 11.707 | 43.328 | 45.642 | 10.645 | — |
| Reserved | [BT](new/BT/README.md) | Short | 4 | 60 | 9.741 | 42.996 | 41.067 | 8.910 | — |
| Reserved | [BU](new/BU/README.md) | Short | 4 | 100 | 11.523 | 41.522 | 43.577 | 11.291 | — |
| Reserved | [BW](new/BW/README.md) | Short | 4 | 40 | 8.876 | 39.142 | 43.248 | 8.310 | — |
| Reserved | [BY](new/BY/README.md) | Short | 4 | 230 | 11.372 | 43.348 | 45.488 | 10.162 | — |
| Reserved | [CI](new/CI/README.md) | Short | 4 | 30 | 10.683 | 42.678 | 44.699 | 9.212 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 4 | 165 | 15.006 | 41.600 | 49.157 | 12.428 | — |
| Reserved | [CO](new/CO/README.md) | Short | 4 | 40 | 11.939 | 46.221 | 46.075 | 9.758 | — |
| Reserved | [CR](new/CR/README.md) | Short | 4 | 115 | 10.742 | 44.403 | 46.401 | 12.110 | — |
| Reserved | [D](new/D/README.md) | Middle | 37 | 26,714 | 9.685 | 45.881 | 45.815 | 10.561 | — |
| Reserved | [G](new/G/README.md) | Middle | 14 | 30,590 | 8.971 | 42.191 | 52.504 | 8.783 | — |
| Reserved | [R](new/R/README.md) | Middle | 30 | 27,000 | 10.400 | 37.246 | 42.498 | 8.042 | — |
| Reserved | [V](new/V/README.md) | Middle | 18 | 29,241 | 14.214 | 46.757 | 43.224 | 14.057 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 37 | 26,011 | 9.247 | 44.035 | 42.738 | 11.177 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 10 | 35,995 | 10.715 | 44.079 | 48.725 | 9.857 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 37 | 26,011 | 9.116 | 43.921 | 43.266 | 9.049 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 17 | 25,194 | 10.665 | 42.254 | 45.331 | 9.432 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 37 | 26,011 | 11.745 | 44.588 | 42.816 | 9.986 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 17 | 27,132 | 12.496 | 44.888 | 46.537 | 9.425 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 37 | 26,011 | 10.002 | 45.446 | 44.321 | 11.749 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 16 | 29,376 | 12.073 | 50.099 | 43.797 | 13.917 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 37 | 26,714 | 9.314 | 42.017 | 44.882 | 8.501 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 19 | 25,270 | 11.078 | 46.955 | 46.251 | 11.076 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 37 | 25,308 | 10.643 | 44.276 | 43.806 | 10.181 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 17 | 27,285 | 10.513 | 44.127 | 44.586 | 9.662 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 36 | 25,308 | 13.816 | 46.366 | 41.460 | 13.796 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 18 | 29,241 | 9.573 | 44.106 | 42.604 | 9.495 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 37 | 26,011 | 10.373 | 42.359 | 44.998 | 10.233 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 14 | 30,590 | 12.415 | 42.219 | 44.471 | 8.505 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 37 | 25,308 | 9.456 | 45.852 | 44.635 | 8.813 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 17 | 30,039 | 14.905 | 45.969 | 47.496 | 11.173 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 37 | 26,011 | 9.271 | 44.911 | 48.693 | 9.966 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 18 | 26,505 | 10.094 | 43.744 | 41.535 | 9.296 | — |
| Reserved | [D](new/D/README.md) | Large | 171 | 2,529,432 | 15.939 | 64.590 | 226.367 | 12.886 | — |
| Reserved | [G](new/G/README.md) | Large | 43 | 2,616,636 | 12.446 | 47.228 | 208.706 | 13.561 | — |
| Reserved | [R](new/R/README.md) | Large | 136 | 2,515,456 | 14.959 | 47.978 | 174.822 | 12.564 | — |
| Reserved | [V](new/V/README.md) | Large | 56 | 2,547,216 | 14.159 | 50.500 | 175.259 | 13.996 | — |
| Reserved | [AA](new/AA/README.md) | Large | 171 | 2,514,726 | 9.842 | 51.493 | 136.974 | 18.784 | — |
| Reserved | [AE](new/AE/README.md) | Large | 29 | 2,618,323 | 11.131 | 50.023 | 148.163 | 17.500 | — |
| Reserved | [AM](new/AM/README.md) | Large | 171 | 2,514,726 | 15.208 | 44.809 | 115.517 | 21.625 | — |
| Reserved | [AN](new/AN/README.md) | Large | 56 | 2,607,332 | 15.164 | 54.137 | 140.656 | 15.928 | — |
| Reserved | [AS](new/AS/README.md) | Large | 171 | 2,514,726 | 13.811 | 49.041 | 112.149 | 11.531 | — |
| Reserved | [AY](new/AY/README.md) | Large | 56 | 2,669,044 | 14.117 | 48.985 | 138.145 | 13.331 | — |
| Reserved | [BD](new/BD/README.md) | Large | 171 | 2,514,726 | 14.074 | 54.201 | 125.405 | 10.843 | — |
| Reserved | [BH](new/BH/README.md) | Large | 50 | 2,666,875 | 13.903 | 48.175 | 160.881 | 12.818 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 171 | 2,529,432 | 12.700 | 45.166 | 189.756 | 14.273 | — |
| Reserved | [BO](new/BO/README.md) | Large | 62 | 2,583,168 | 15.795 | 53.371 | 147.309 | 19.441 | — |
| Reserved | [BP](new/BP/README.md) | Large | 171 | 2,500,020 | 12.383 | 58.002 | 120.992 | 15.815 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 54 | 2,572,515 | 13.677 | 51.734 | 203.336 | 13.406 | — |
| Reserved | [BT](new/BT/README.md) | Large | 170 | 2,500,020 | 16.383 | 49.461 | 190.889 | 19.776 | — |
| Reserved | [BU](new/BU/README.md) | Large | 56 | 2,547,216 | 11.836 | 51.169 | 171.378 | 13.059 | — |
| Reserved | [BW](new/BW/README.md) | Large | 171 | 2,514,726 | 23.403 | 47.756 | 165.100 | 12.061 | — |
| Reserved | [BY](new/BY/README.md) | Large | 43 | 2,616,636 | 14.612 | 50.338 | 181.278 | 13.592 | — |
| Reserved | [CI](new/CI/README.md) | Large | 171 | 2,500,020 | 13.831 | 59.485 | 113.192 | 13.581 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 54 | 2,654,190 | 22.359 | 50.682 | 209.460 | 12.532 | — |
| Reserved | [CO](new/CO/README.md) | Large | 171 | 2,514,726 | 10.324 | 59.174 | 153.304 | 13.350 | — |
| Reserved | [CR](new/CR/README.md) | Large | 58 | 2,506,615 | 13.742 | 59.391 | 195.081 | 13.896 | — |
| Reserved | [D](new/D/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,001,000,000,000,000,500,000,000,000 | 13.273 | 42.354 | — | 11.018 | — |
| Reserved | [G](new/G/README.md) | Trillion | 1,000,000,000,000 | 750,000,000,000,666,666,666,666,416,666,666,666,500,000,000,000 | 9.269 | 43.190 | — | 9.178 | — |
| Reserved | [R](new/R/README.md) | Trillion | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000,000,000,000,000 | 10.221 | 46.607 | — | 10.756 | — |
| Reserved | [V](new/V/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,000,500,000,000,000,250,000,000,000,000,000,000,000 | 12.592 | 44.868 | — | 9.086 | — |
| Reserved | [AA](new/AA/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 12.057 | 39.675 | — | 8.511 | — |
| Reserved | [AE](new/AE/README.md) | Trillion | 1,000,000,000,000 | 3,749,999,999,998,666,666,666,664,916,666,666,667,000,000,000,000 | 8.072 | 36.837 | — | 8.213 | — |
| Reserved | [AM](new/AM/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 11.349 | 42.508 | — | 12.541 | — |
| Reserved | [AN](new/AN/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,000,833,333,333,334,083,333,333,333,500,000,000,000 | 9.593 | 40.821 | — | 9.512 | — |
| Reserved | [AS](new/AS/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 10.563 | 42.090 | — | 9.648 | — |
| Reserved | [AY](new/AY/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,001,166,666,666,668,416,666,666,667,500,000,000,000 | 11.525 | 46.835 | — | 11.161 | — |
| Reserved | [BD](new/BD/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 12.583 | 44.340 | — | 11.832 | — |
| Reserved | [BH](new/BH/README.md) | Trillion | 1,000,000,000,000 | 416,666,666,667,166,666,666,666,750,000,000,000,000,000,000,000 | 11.835 | 45.397 | — | 9.831 | — |
| Reserved | [BJ](new/BJ/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,001,000,000,000,000,500,000,000,000 | 11.958 | 44.128 | — | 10.984 | — |
| Reserved | [BO](new/BO/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000,000,000,000,000 | 12.163 | 44.781 | — | 10.108 | — |
| Reserved | [BP](new/BP/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,999,999,999,999,500,000,000,000 | 10.062 | 41.264 | — | 9.500 | — |
| Reserved | [BQ](new/BQ/README.md) | Trillion | 1,000,000,000,000 | 291,666,666,667,250,000,000,000,208,333,333,333,250,000,000,000 | 9.243 | 46.175 | — | 9.133 | — |
| Reserved | [BT](new/BT/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,001,500,000,000,001,000,000,000,000 | 11.147 | 43.222 | — | 9.745 | — |
| Reserved | [BU](new/BU/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,000,500,000,000,000,250,000,000,000,000,000,000,000 | 8.395 | 42.293 | — | 9.563 | — |
| Reserved | [BW](new/BW/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 9.884 | 41.347 | — | 9.225 | — |
| Reserved | [BY](new/BY/README.md) | Trillion | 1,000,000,000,000 | 750,000,000,000,666,666,666,666,416,666,666,666,500,000,000,000 | 8.781 | 39.937 | — | 8.978 | — |
| Reserved | [CI](new/CI/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,999,999,999,999,500,000,000,000 | 9.662 | 41.859 | — | 12.455 | — |
| Reserved | [CJ](new/CJ/README.md) | Trillion | 1,000,000,000,000 | 291,666,666,667,750,000,000,001,208,333,333,333,750,000,000,000 | 12.950 | 45.630 | — | 12.722 | — |
| Reserved | [CO](new/CO/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 12.463 | 45.350 | — | 11.380 | — |
| Reserved | [CR](new/CR/README.md) | Trillion | 1,000,000,000,000 | 208,333,333,334,083,333,333,334,125,000,000,000,250,000,000,000 | 10.569 | 46.095 | — | 8.894 | — |
| Familiar | [D](../range-sums/loop/D/README.md) | Short | 4 | 10 | 11.928 | 49.999 | 44.367 | 9.659 | 11.460 |
| Familiar | [G](../range-sums/loop/G/README.md) | Short | 4 | 4 | 15.128 | 53.848 | 47.369 | 11.126 | 12.234 |
| Familiar | [R](../range-sums/loop/R/README.md) | Short | 4 | 35 | 14.475 | 44.764 | 48.034 | 10.031 | 15.271 |
| Familiar | [V](../range-sums/loop/V/README.md) | Short | 4 | 6 | 9.753 | 41.139 | 37.538 | 8.526 | 9.642 |
| Familiar | [AA](../range-sums/loop/AA/README.md) | Short | 4 | 4 | 10.162 | 42.284 | 50.087 | 9.027 | 10.202 |
| Familiar | [AE](../range-sums/loop/AE/README.md) | Short | 4 | 80 | 9.589 | 41.774 | 40.338 | 10.078 | 10.188 |
| Familiar | [AM](../range-sums/loop/AM/README.md) | Short | 4 | 6 | 11.621 | 42.235 | 42.419 | 8.344 | 8.705 |
| Familiar | [AN](../range-sums/loop/AN/README.md) | Short | 4 | 64 | 9.828 | 42.993 | 49.102 | 9.193 | 8.828 |
| Familiar | [AS](../range-sums/loop/AS/README.md) | Short | 4 | 5 | 12.526 | 45.691 | 45.017 | 10.422 | 9.561 |
| Familiar | [AY](../range-sums/loop/AY/README.md) | Short | 4 | 16 | 9.273 | 45.836 | 47.862 | 8.919 | 8.558 |
| Familiar | [BD](../range-sums/loop/BD/README.md) | Short | 4 | 4 | 10.446 | 43.763 | 41.629 | 9.213 | 11.193 |
| Familiar | [BH](../range-sums/loop/BH/README.md) | Short | 4 | 100 | 11.406 | 41.326 | 39.356 | 10.430 | 8.333 |
| Familiar | [BJ](../range-sums/loop/BJ/README.md) | Short | 4 | 6 | 10.492 | 45.565 | 45.275 | 10.149 | 9.510 |
| Familiar | [BO](../range-sums/loop/BO/README.md) | Short | 4 | 30 | 11.576 | 45.242 | 42.739 | 11.712 | 8.311 |
| Familiar | [BP](../range-sums/loop/BP/README.md) | Short | 4 | 35 | 10.759 | 45.967 | 46.844 | 10.614 | 9.101 |
| Familiar | [BQ](../range-sums/loop/BQ/README.md) | Short | 4 | 14 | 8.947 | 43.824 | 44.942 | 8.464 | 8.925 |
| Familiar | [BT](../range-sums/loop/BT/README.md) | Short | 4 | 20 | 12.539 | 45.179 | 43.839 | 9.385 | 11.416 |
| Familiar | [BU](../range-sums/loop/BU/README.md) | Short | 4 | 35 | 11.203 | 42.992 | 40.672 | 10.625 | 8.292 |
| Familiar | [BW](../range-sums/loop/BW/README.md) | Short | 4 | 16 | 11.854 | 40.332 | 45.708 | 10.388 | 9.950 |
| Familiar | [BY](../range-sums/loop/BY/README.md) | Short | 4 | 30 | 9.623 | 41.294 | 38.571 | 10.297 | 8.155 |
| Familiar | [CI](../range-sums/loop/CI/README.md) | Short | 4 | 1 | 9.435 | 44.902 | 45.338 | 8.819 | 8.397 |
| Familiar | [CJ](../range-sums/loop/CJ/README.md) | Short | 4 | 10 | 10.012 | 40.076 | 43.921 | 9.101 | 9.509 |
| Familiar | [CO](../range-sums/loop/CO/README.md) | Short | 4 | 40 | 13.948 | 43.615 | 46.831 | 11.643 | 9.933 |
| Familiar | [CR](../range-sums/loop/CR/README.md) | Short | 4 | 35 | 9.389 | 43.738 | 39.021 | 9.648 | 8.470 |
| Familiar | [D](../range-sums/loop/D/README.md) | Middle | 224 | 25,200 | 9.956 | 46.739 | 48.768 | 14.538 | 11.939 |
| Familiar | [G](../range-sums/loop/G/README.md) | Middle | 55 | 26,235 | 11.006 | 43.775 | 45.743 | 10.608 | 11.126 |
| Familiar | [R](../range-sums/loop/R/README.md) | Middle | 27 | 27,405 | 12.179 | 47.528 | 47.497 | 9.245 | 9.146 |
| Familiar | [V](../range-sums/loop/V/README.md) | Middle | 225 | 25,200 | 11.279 | 44.528 | 44.525 | 9.331 | 10.265 |
| Familiar | [AA](../range-sums/loop/AA/README.md) | Middle | 55 | 26,235 | 10.255 | 45.485 | 45.199 | 9.656 | 10.205 |
| Familiar | [AE](../range-sums/loop/AE/README.md) | Middle | 17 | 27,744 | 10.832 | 46.816 | 54.205 | 16.415 | 9.050 |
| Familiar | [AM](../range-sums/loop/AM/README.md) | Middle | 225 | 25,200 | 13.842 | 43.258 | 53.268 | 9.211 | 11.145 |
| Familiar | [AN](../range-sums/loop/AN/README.md) | Middle | 30 | 27,000 | 11.812 | 44.910 | 44.554 | 12.095 | 11.270 |
| Familiar | [AS](../range-sums/loop/AS/README.md) | Middle | 29 | 27,405 | 11.009 | 45.810 | 51.974 | 10.024 | 12.098 |
| Familiar | [AY](../range-sums/loop/AY/README.md) | Middle | 159 | 25,281 | 9.475 | 39.767 | 43.896 | 9.110 | 8.395 |
| Familiar | [BD](../range-sums/loop/BD/README.md) | Middle | 55 | 26,235 | 8.738 | 39.530 | 40.172 | 8.257 | 8.888 |
| Familiar | [BH](../range-sums/loop/BH/README.md) | Middle | 18 | 29,241 | 12.408 | 46.569 | 44.983 | 9.596 | 10.979 |
| Familiar | [BJ](../range-sums/loop/BJ/README.md) | Middle | 225 | 25,200 | 9.307 | 38.756 | 40.612 | 9.290 | 9.954 |
| Familiar | [BO](../range-sums/loop/BO/README.md) | Middle | 42 | 25,585 | 8.916 | 40.018 | 38.653 | 11.503 | 8.309 |
| Familiar | [BP](../range-sums/loop/BP/README.md) | Middle | 27 | 27,405 | 11.053 | 44.145 | 42.392 | 10.626 | 11.427 |
| Familiar | [BQ](../range-sums/loop/BQ/README.md) | Middle | 223 | 25,199 | 8.341 | 40.894 | 38.171 | 7.712 | 9.875 |
| Familiar | [BT](../range-sums/loop/BT/README.md) | Middle | 53 | 26,235 | 11.990 | 42.135 | 40.335 | 11.839 | 13.601 |
| Familiar | [BU](../range-sums/loop/BU/README.md) | Middle | 27 | 27,405 | 9.623 | 37.414 | 39.044 | 8.459 | 8.265 |
| Familiar | [BW](../range-sums/loop/BW/README.md) | Middle | 159 | 25,281 | 13.727 | 44.322 | 46.578 | 8.152 | 8.454 |
| Familiar | [BY](../range-sums/loop/BY/README.md) | Middle | 42 | 25,585 | 8.670 | 45.320 | 39.197 | 11.334 | 8.106 |
| Familiar | [CI](../range-sums/loop/CI/README.md) | Middle | 30 | 27,405 | 9.926 | 46.776 | 54.361 | 11.635 | 9.315 |
| Familiar | [CJ](../range-sums/loop/CJ/README.md) | Middle | 224 | 25,200 | 12.390 | 44.208 | 48.725 | 11.380 | 9.802 |
| Familiar | [CO](../range-sums/loop/CO/README.md) | Middle | 37 | 26,011 | 13.891 | 54.612 | 50.480 | 14.012 | 11.266 |
| Familiar | [CR](../range-sums/loop/CR/README.md) | Middle | 27 | 27,405 | 12.893 | 44.434 | 46.905 | 9.379 | 11.066 |
| Familiar | [D](../range-sums/loop/D/README.md) | Large | 2,236 | 2,500,966 | 15.705 | 50.828 | 216.864 | 15.419 | 12.037 |
| Familiar | [G](../range-sums/loop/G/README.md) | Large | 248 | 2,511,496 | 14.705 | 49.362 | 200.131 | 13.570 | 15.821 |
| Familiar | [R](../range-sums/loop/R/README.md) | Large | 87 | 2,555,190 | 12.948 | 47.828 | 167.879 | 14.110 | 11.624 |
| Familiar | [V](../range-sums/loop/V/README.md) | Large | 2,237 | 2,500,966 | 13.881 | 44.923 | 144.186 | 12.390 | 15.231 |
| Familiar | [AA](../range-sums/loop/AA/README.md) | Large | 248 | 2,511,496 | 22.137 | 49.024 | 201.240 | 13.337 | 12.516 |
| Familiar | [AE](../range-sums/loop/AE/README.md) | Large | 53 | 2,629,224 | 14.149 | 45.088 | 194.212 | 13.991 | 13.990 |
| Familiar | [AM](../range-sums/loop/AM/README.md) | Large | 2,237 | 2,500,966 | 17.462 | 50.201 | 243.999 | 13.062 | 15.160 |
| Familiar | [AN](../range-sums/loop/AN/README.md) | Large | 136 | 2,515,456 | 12.310 | 41.907 | 200.906 | 11.036 | 20.733 |
| Familiar | [AS](../range-sums/loop/AS/README.md) | Large | 89 | 2,555,190 | 22.189 | 44.807 | 204.187 | 8.919 | 15.257 |
| Familiar | [AY](../range-sums/loop/AY/README.md) | Large | 1,582 | 2,502,724 | 18.702 | 49.709 | 445.714 | 14.766 | 13.368 |
| Familiar | [BD](../range-sums/loop/BD/README.md) | Large | 248 | 2,511,496 | 15.305 | 50.056 | 155.918 | 13.151 | 20.058 |
| Familiar | [BH](../range-sums/loop/BH/README.md) | Large | 56 | 2,547,216 | 15.919 | 42.923 | 196.286 | 13.718 | 13.502 |
| Familiar | [BJ](../range-sums/loop/BJ/README.md) | Large | 2,237 | 2,500,966 | 14.623 | 53.240 | 346.575 | 15.476 | 12.350 |
| Familiar | [BO](../range-sums/loop/BO/README.md) | Large | 196 | 2,529,086 | 16.417 | 53.903 | 156.800 | 13.475 | 11.491 |
| Familiar | [BP](../range-sums/loop/BP/README.md) | Large | 87 | 2,555,190 | 9.878 | 44.328 | 201.069 | 9.782 | 14.924 |
| Familiar | [BQ](../range-sums/loop/BQ/README.md) | Large | 2,235 | 2,500,965 | 13.990 | 51.312 | 194.866 | 12.417 | 10.886 |
| Familiar | [BT](../range-sums/loop/BT/README.md) | Large | 246 | 2,511,496 | 10.970 | 49.161 | 212.141 | 11.325 | 16.155 |
| Familiar | [BU](../range-sums/loop/BU/README.md) | Large | 87 | 2,555,190 | 15.373 | 48.707 | 183.849 | 16.397 | 8.389 |
| Familiar | [BW](../range-sums/loop/BW/README.md) | Large | 1,582 | 2,502,724 | 12.881 | 48.955 | 324.208 | 13.189 | 18.068 |
| Familiar | [BY](../range-sums/loop/BY/README.md) | Large | 196 | 2,529,086 | 10.469 | 48.597 | 175.979 | 12.877 | 10.834 |
| Familiar | [CI](../range-sums/loop/CI/README.md) | Large | 90 | 2,555,190 | 16.495 | 48.327 | 182.673 | 9.619 | 12.311 |
| Familiar | [CJ](../range-sums/loop/CJ/README.md) | Large | 2,236 | 2,500,966 | 12.732 | 49.201 | 187.456 | 15.505 | 13.050 |
| Familiar | [CO](../range-sums/loop/CO/README.md) | Large | 171 | 2,514,726 | 13.871 | 53.065 | 258.157 | 12.001 | 13.941 |
| Familiar | [CR](../range-sums/loop/CR/README.md) | Large | 87 | 2,555,190 | 15.017 | 48.121 | 203.245 | 15.674 | 11.246 |
| Familiar | [D](../range-sums/loop/D/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 8.710 | 38.707 | — | 8.594 | 8.090 |
| Familiar | [G](../range-sums/loop/G/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 8.681 | 43.425 | — | 10.031 | 9.119 |
| Familiar | [R](../range-sums/loop/R/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 11.586 | 45.857 | — | 10.537 | 9.908 |
| Familiar | [V](../range-sums/loop/V/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 8.956 | 40.424 | — | 10.305 | 10.453 |
| Familiar | [AA](../range-sums/loop/AA/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 9.080 | 46.981 | — | 9.132 | 8.163 |
| Familiar | [AE](../range-sums/loop/AE/README.md) | Trillion | 1,000,000,000,000 | 333,333,333,333,333,333,333,333,000,000,000,000,000,000,000,000 | 10.524 | 51.071 | — | 9.044 | 9.280 |
| Familiar | [AM](../range-sums/loop/AM/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 9.780 | 38.496 | — | 8.118 | 8.150 |
| Familiar | [AN](../range-sums/loop/AN/README.md) | Trillion | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000,000,000,000,000 | 9.954 | 50.731 | — | 12.659 | 11.022 |
| Familiar | [AS](../range-sums/loop/AS/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,583,333,333,333,291,666,666,666,750,000,000,000 | 8.915 | 45.460 | — | 8.323 | 8.226 |
| Familiar | [AY](../range-sums/loop/AY/README.md) | Trillion | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000 | 10.140 | 43.893 | — | 12.083 | 9.329 |
| Familiar | [BD](../range-sums/loop/BD/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 9.397 | 38.989 | — | 8.507 | 8.966 |
| Familiar | [BH](../range-sums/loop/BH/README.md) | Trillion | 1,000,000,000,000 | 250,000,000,000,500,000,000,000,250,000,000,000,000,000,000,000 | 10.012 | 43.729 | — | 8.546 | 9.544 |
| Familiar | [BJ](../range-sums/loop/BJ/README.md) | Trillion | 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 11.147 | 45.815 | — | 9.731 | 10.661 |
| Familiar | [BO](../range-sums/loop/BO/README.md) | Trillion | 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 11.349 | 46.719 | — | 10.728 | 13.320 |
| Familiar | [BP](../range-sums/loop/BP/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 10.402 | 45.107 | — | 10.288 | 8.626 |
| Familiar | [BQ](../range-sums/loop/BQ/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,001,500,000,000,000 | 13.859 | 43.923 | — | 11.814 | 10.134 |
| Familiar | [BT](../range-sums/loop/BT/README.md) | Trillion | 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 11.166 | 43.483 | — | 9.866 | 9.271 |
| Familiar | [BU](../range-sums/loop/BU/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 13.407 | 43.423 | — | 12.047 | 11.873 |
| Familiar | [BW](../range-sums/loop/BW/README.md) | Trillion | 1,000,000,000,000 | 1,000,000,000,000,000,000,000,000 | 8.570 | 40.114 | — | 8.939 | 7.556 |
| Familiar | [BY](../range-sums/loop/BY/README.md) | Trillion | 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 9.282 | 44.704 | — | 8.477 | 8.934 |
| Familiar | [CI](../range-sums/loop/CI/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,416,666,666,667,124,999,999,999,750,000,000,000 | 8.676 | 54.434 | — | 9.659 | 9.876 |
| Familiar | [CJ](../range-sums/loop/CJ/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 10.118 | 42.921 | — | 9.593 | 9.464 |
| Familiar | [CO](../range-sums/loop/CO/README.md) | Trillion | 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 13.934 | 43.171 | — | 12.889 | 14.789 |
| Familiar | [CR](../range-sums/loop/CR/README.md) | Trillion | 1,000,000,000,000 | 41,666,666,666,916,666,666,667,125,000,000,000,250,000,000,000 | 10.005 | 42.961 | — | 11.350 | 8.701 |
