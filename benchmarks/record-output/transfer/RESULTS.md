# What does it cost to find the changes?

The [follow-up](PLAN.md) measures prepared inputs. The two input formats split the methods into separate comparisons. FastIDs, F and Package receive version IDs. Direct, Fast, Layout, Discover and Groups receive ordinary name-to-value dictionaries. FastIDs and Fast turn off cycle detection on known acyclic inputs. Layout also tries to reuse the previous sorted key order. Raw takes the fastest of Direct, Fast and Layout per stream in hindsight. Discover assigns versions before calling Package. Groups compares its own group signatures. [Package](../../../docs/snapshots.md) uses the public standard-library encoder with cycle detection. [F](../F/README.md) is the original research candidate.

Each cell in the timing tables gives milliseconds. Each stream uses a new encoder, one excluded warm pass and eight measured rounds with balanced order. We take each median separately before summing. The first-response clock includes setup. The full clock also includes that first response, every later reply and release of the encoder. Git, parsing, constructing inputs, imports and writing to a socket are outside both clocks. The inputs were known before this comparison.

## Complete streams

| Inputs and Python | FastIDs | F | Package | Direct | Fast | Layout | Discover | Groups | Raw |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [generated 3.13.18](generated313.json) | 35.719 | 15.161 | 20.396 | 46.732 | 35.248 | 33.268 | 49.705 | 42.792 | 33.234 |
| [generated 3.15.3](generated315.json) | 26.310 | 12.206 | 17.287 | 35.764 | 25.770 | 23.915 | 47.062 | 36.936 | 23.891 |
| [projects 3.13.18](projects313.json) | 39.687 | 9.468 | 11.753 | 54.669 | 38.800 | 38.158 | 37.984 | 48.314 | 37.990 |

A ratio above 1 favors the method over the indicated comparison. A win requires a strictly lower median.

| Inputs and Python | Method | Comparison | Ratio | Wins | Losses or ties |
|---|---:|---:|---:|---:|---:|
| [generated 3.13.18](generated313.json) | Package | FastIDs | 1.7513× | 14 | 10 |
| [generated 3.13.18](generated313.json) | F | FastIDs | 2.3560× | 22 | 2 |
| [generated 3.13.18](generated313.json) | Discover | Raw | 0.6686× | 6 | 18 |
| [generated 3.13.18](generated313.json) | Groups | Raw | 0.7766× | 4 | 20 |
| [generated 3.15.3](generated315.json) | Package | FastIDs | 1.5220× | 14 | 10 |
| [generated 3.15.3](generated315.json) | F | FastIDs | 2.1556× | 20 | 4 |
| [generated 3.15.3](generated315.json) | Discover | Raw | 0.5077× | 0 | 24 |
| [generated 3.15.3](generated315.json) | Groups | Raw | 0.6468× | 0 | 24 |
| [projects 3.13.18](projects313.json) | Package | FastIDs | 3.3768× | 8 | 0 |
| [projects 3.13.18](projects313.json) | F | FastIDs | 4.1918× | 8 | 0 |
| [projects 3.13.18](projects313.json) | Discover | Raw | 1.0002× | 3 | 5 |
| [projects 3.13.18](projects313.json) | Groups | Raw | 0.7863× | 6 | 2 |

## First responses

| Inputs and Python | FastIDs | F | Package | Direct | Fast | Layout | Discover | Groups | Raw |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [generated 3.13.18](generated313.json) | 1.638 | 1.664 | 2.441 | 2.113 | 1.605 | 1.601 | 3.766 | 3.576 | 1.586 |
| [generated 3.15.3](generated315.json) | 1.193 | 1.404 | 2.221 | 1.627 | 1.166 | 1.161 | 3.548 | 3.119 | 1.152 |
| [projects 3.13.18](projects313.json) | 2.496 | 3.448 | 5.245 | 3.346 | 2.449 | 2.448 | 6.705 | 5.061 | 2.406 |

A ratio above 1 favors the method over the indicated comparison. A win requires a strictly lower median.

| Inputs and Python | Method | Comparison | Ratio | Wins | Losses or ties |
|---|---:|---:|---:|---:|---:|
| [generated 3.13.18](generated313.json) | Package | FastIDs | 0.6711× | 6 | 18 |
| [generated 3.13.18](generated313.json) | F | FastIDs | 0.9844× | 6 | 18 |
| [generated 3.13.18](generated313.json) | Discover | Raw | 0.4211× | 0 | 24 |
| [generated 3.13.18](generated313.json) | Groups | Raw | 0.4435× | 0 | 24 |
| [generated 3.15.3](generated315.json) | Package | FastIDs | 0.5372× | 6 | 18 |
| [generated 3.15.3](generated315.json) | F | FastIDs | 0.8500× | 6 | 18 |
| [generated 3.15.3](generated315.json) | Discover | Raw | 0.3246× | 0 | 24 |
| [generated 3.15.3](generated315.json) | Groups | Raw | 0.3692× | 0 | 24 |
| [projects 3.13.18](projects313.json) | Package | FastIDs | 0.4760× | 0 | 8 |
| [projects 3.13.18](projects313.json) | F | FastIDs | 0.7241× | 0 | 8 |
| [projects 3.13.18](projects313.json) | Discover | Raw | 0.3587× | 0 | 8 |
| [projects 3.13.18](projects313.json) | Groups | Raw | 0.4753× | 0 | 8 |

## Full streams by case

### [generated 3.13.18](generated313.json)

| Stream | FastIDs | F | Package | Direct | Fast | Layout | Discover | Groups | FastIDs / Package | Raw / Discover |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N/n-paper-facets/412937 | 0.655 | 0.621 | 0.871 | 0.817 | 0.623 | 0.526 | 1.421 | 0.817 | 0.75× | 0.37× |
| N/n-paper-facets/710239 | 0.652 | 0.639 | 0.933 | 0.846 | 0.640 | 0.543 | 1.479 | 0.830 | 0.70× | 0.37× |
| N/n-swatch-matches/412937 | 1.651 | 0.362 | 0.474 | 2.239 | 1.650 | 1.591 | 1.483 | 1.973 | 3.48× | 1.07× |
| N/n-swatch-matches/710239 | 1.679 | 0.375 | 0.520 | 2.261 | 1.659 | 1.587 | 1.518 | 1.793 | 3.23× | 1.05× |
| O/o-bin-balances/412937 | 0.846 | 0.778 | 1.186 | 1.058 | 0.818 | 0.711 | 2.110 | 1.042 | 0.71× | 0.34× |
| O/o-bin-balances/710239 | 0.847 | 0.696 | 1.262 | 1.061 | 0.819 | 0.734 | 2.173 | 1.057 | 0.67× | 0.34× |
| O/o-shop-assortments/412937 | 2.454 | 0.258 | 0.269 | 3.191 | 2.479 | 2.264 | 2.216 | 3.178 | 9.13× | 1.02× |
| O/o-shop-assortments/710239 | 2.443 | 0.246 | 0.261 | 3.197 | 2.460 | 2.282 | 2.168 | 3.033 | 9.37× | 1.05× |
| P/build-graph-edits/412937 | 0.550 | 0.117 | 0.149 | 0.746 | 0.536 | 0.508 | 0.647 | 0.683 | 3.70× | 0.78× |
| P/build-graph-edits/710239 | 0.559 | 0.113 | 0.150 | 0.754 | 0.543 | 0.508 | 0.653 | 0.689 | 3.73× | 0.78× |
| P/build-matrix-results/412937 | 1.161 | 0.888 | 1.214 | 1.535 | 1.156 | 1.087 | 2.202 | 1.972 | 0.96× | 0.49× |
| P/build-matrix-results/710239 | 1.183 | 0.896 | 1.251 | 1.633 | 1.183 | 1.118 | 2.228 | 2.027 | 0.95× | 0.50× |
| Q/handbook-moves/412937 | 1.007 | 0.487 | 0.576 | 1.239 | 1.005 | 0.949 | 1.481 | 1.332 | 1.75× | 0.64× |
| Q/handbook-moves/710239 | 1.055 | 0.524 | 0.616 | 1.270 | 1.037 | 0.989 | 1.530 | 1.392 | 1.71× | 0.65× |
| Q/manuscript-edits/412937 | 1.157 | 0.240 | 0.338 | 1.794 | 1.110 | 1.132 | 1.435 | 1.621 | 3.42× | 0.77× |
| Q/manuscript-edits/710239 | 1.141 | 0.256 | 0.378 | 1.730 | 1.093 | 1.105 | 1.479 | 1.660 | 3.02× | 0.74× |
| R/r-fan-vibration/412937 | 1.423 | 1.377 | 1.751 | 1.714 | 1.339 | 1.236 | 2.729 | 1.857 | 0.81× | 0.45× |
| R/r-fan-vibration/710239 | 1.310 | 1.296 | 1.698 | 1.684 | 1.294 | 1.220 | 2.673 | 1.754 | 0.77× | 0.46× |
| R/r-sensor-status/412937 | 2.296 | 0.327 | 0.438 | 2.964 | 2.249 | 2.149 | 2.340 | 1.752 | 5.24× | 0.92× |
| R/r-sensor-status/710239 | 2.298 | 0.324 | 0.437 | 2.943 | 2.247 | 2.158 | 2.340 | 1.755 | 5.26× | 0.92× |
| S/catalog-validation-upgrade/412937 | 1.949 | 1.979 | 2.625 | 2.531 | 1.933 | 1.878 | 4.217 | 2.739 | 0.74× | 0.45× |
| S/catalog-validation-upgrade/710239 | 1.943 | 1.966 | 2.596 | 2.553 | 1.932 | 1.875 | 4.202 | 2.756 | 0.75× | 0.45× |
| S/pickup-policy-defaults/412937 | 2.735 | 0.214 | 0.204 | 3.468 | 2.712 | 2.567 | 2.501 | 2.551 | 13.41× | 1.03× |
| S/pickup-policy-defaults/710239 | 2.724 | 0.183 | 0.199 | 3.503 | 2.731 | 2.551 | 2.480 | 2.528 | 13.68× | 1.03× |

### [generated 3.15.3](generated315.json)

| Stream | FastIDs | F | Package | Direct | Fast | Layout | Discover | Groups | FastIDs / Package | Raw / Discover |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N/n-paper-facets/412937 | 0.506 | 0.512 | 0.754 | 0.668 | 0.499 | 0.407 | 1.287 | 0.677 | 0.67× | 0.32× |
| N/n-paper-facets/710239 | 0.516 | 0.536 | 0.813 | 0.676 | 0.502 | 0.408 | 1.341 | 0.679 | 0.63× | 0.30× |
| N/n-swatch-matches/412937 | 1.192 | 0.303 | 0.420 | 1.718 | 1.185 | 1.133 | 1.451 | 1.702 | 2.84× | 0.78× |
| N/n-swatch-matches/710239 | 1.194 | 0.319 | 0.452 | 1.728 | 1.183 | 1.131 | 1.488 | 1.584 | 2.64× | 0.76× |
| O/o-bin-balances/412937 | 0.655 | 0.646 | 1.053 | 0.841 | 0.624 | 0.518 | 1.951 | 0.834 | 0.62× | 0.27× |
| O/o-bin-balances/710239 | 0.659 | 0.637 | 1.217 | 0.844 | 0.626 | 0.522 | 2.095 | 0.841 | 0.54× | 0.25× |
| O/o-shop-assortments/412937 | 1.853 | 0.247 | 0.267 | 2.444 | 1.857 | 1.650 | 2.261 | 2.746 | 6.95× | 0.73× |
| O/o-shop-assortments/710239 | 1.842 | 0.238 | 0.259 | 2.409 | 1.850 | 1.647 | 2.239 | 2.734 | 7.13× | 0.74× |
| P/build-graph-edits/412937 | 0.409 | 0.106 | 0.143 | 0.585 | 0.391 | 0.362 | 0.656 | 0.620 | 2.86× | 0.55× |
| P/build-graph-edits/710239 | 0.424 | 0.110 | 0.145 | 0.589 | 0.395 | 0.370 | 0.692 | 0.633 | 2.92× | 0.54× |
| P/build-matrix-results/412937 | 0.846 | 0.667 | 0.988 | 1.184 | 0.821 | 0.765 | 2.023 | 1.656 | 0.86× | 0.38× |
| P/build-matrix-results/710239 | 0.850 | 0.677 | 0.984 | 1.204 | 0.828 | 0.785 | 2.002 | 1.665 | 0.86× | 0.39× |
| Q/handbook-moves/412937 | 0.809 | 0.506 | 0.597 | 1.015 | 0.797 | 0.742 | 1.529 | 1.158 | 1.36× | 0.49× |
| Q/handbook-moves/710239 | 0.790 | 0.493 | 0.587 | 0.991 | 0.788 | 0.737 | 1.491 | 1.151 | 1.35× | 0.49× |
| Q/manuscript-edits/412937 | 0.892 | 0.214 | 0.307 | 1.405 | 0.841 | 0.854 | 1.453 | 1.458 | 2.91× | 0.58× |
| Q/manuscript-edits/710239 | 0.890 | 0.238 | 0.357 | 1.419 | 0.847 | 0.857 | 1.502 | 1.534 | 2.49× | 0.56× |
| R/r-fan-vibration/412937 | 0.950 | 0.919 | 1.305 | 1.277 | 0.932 | 0.855 | 2.213 | 1.351 | 0.73× | 0.39× |
| R/r-fan-vibration/710239 | 0.967 | 0.935 | 1.325 | 1.299 | 0.946 | 0.869 | 2.258 | 1.380 | 0.73× | 0.39× |
| R/r-sensor-status/412937 | 1.687 | 0.309 | 0.424 | 2.237 | 1.648 | 1.532 | 2.339 | 1.688 | 3.98× | 0.66× |
| R/r-sensor-status/710239 | 1.706 | 0.313 | 0.430 | 2.258 | 1.651 | 1.549 | 2.358 | 1.696 | 3.97× | 0.66× |
| S/catalog-validation-upgrade/412937 | 1.410 | 1.453 | 2.036 | 1.925 | 1.392 | 1.346 | 3.691 | 2.162 | 0.69× | 0.36× |
| S/catalog-validation-upgrade/710239 | 1.405 | 1.438 | 2.019 | 1.924 | 1.380 | 1.337 | 3.664 | 2.157 | 0.70× | 0.37× |
| S/pickup-policy-defaults/412937 | 1.927 | 0.207 | 0.206 | 2.563 | 1.897 | 1.774 | 2.545 | 2.416 | 9.36× | 0.70× |
| S/pickup-policy-defaults/710239 | 1.933 | 0.181 | 0.202 | 2.560 | 1.891 | 1.764 | 2.535 | 2.412 | 9.58× | 0.70× |

### [projects 3.13.18](projects313.json)

| Stream | FastIDs | F | Package | Direct | Fast | Layout | Discover | Groups | FastIDs / Package | Raw / Discover |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| flask/lines | 0.519 | 0.119 | 0.183 | 0.617 | 0.456 | 0.468 | 0.550 | 0.243 | 2.84× | 0.83× |
| flask/structure | 2.243 | 0.335 | 0.469 | 3.149 | 2.267 | 2.244 | 1.799 | 1.393 | 4.78× | 1.25× |
| pytest/lines | 1.870 | 0.378 | 0.534 | 2.143 | 1.656 | 1.681 | 1.682 | 0.713 | 3.50× | 0.98× |
| pytest/structure | 8.775 | 1.296 | 1.715 | 11.962 | 9.199 | 9.019 | 6.554 | 5.133 | 5.12× | 1.38× |
| requests/lines | 0.221 | 0.064 | 0.088 | 0.266 | 0.193 | 0.201 | 0.249 | 0.134 | 2.50× | 0.78× |
| requests/structure | 0.822 | 0.121 | 0.170 | 1.145 | 0.794 | 0.799 | 0.673 | 0.496 | 4.85× | 1.18× |
| speedups/lines | 5.676 | 2.893 | 3.264 | 6.654 | 4.969 | 5.088 | 7.134 | 8.111 | 1.74× | 0.70× |
| speedups/structure | 19.560 | 4.262 | 5.329 | 28.733 | 19.265 | 18.658 | 19.344 | 32.090 | 3.67× | 0.96× |

The [measurement code](measure.py) matches every response to an independent answer and checks project snapshots against the [saved Git runs](../../../labs/history/live/results.json). Offline checks regenerate the synthetic inputs. Project input reconstruction requires the public Git objects. The saved project output lengths, hashes and row counts can be checked offline.
