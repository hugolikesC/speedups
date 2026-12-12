# Fresh Python processes

24 measured launches per arm and case after two warmups.
Times are medians through process exit. Ratios and savings are medians of paired
block comparisons. Positive savings favor current. MAD measures the typical absolute
deviation from median savings. The plain control measures startup noise.

| Python | Case | Eager ms | Current ms | Eager/current | Saved ms | MAD ms | Current wins |
|---|---|---:|---:|---:|---:|---:|---:|
| 3.13.18 | plain | 34.709 | 35.028 | 0.997 | -0.121 | 0.567 | 4/12 |
| 3.13.18 | import | 87.747 | 36.671 | 2.422 | +50.610 | 2.449 | 12/12 |
| 3.13.18 | fixed | 92.745 | 47.298 | 1.940 | +43.652 | 1.150 | 12/12 |
| 3.13.18 | graph | 95.913 | 44.002 | 2.089 | +50.277 | 2.946 | 12/12 |
| 3.13.18 | adaptive | 94.176 | 47.690 | 1.968 | +46.607 | 2.124 | 12/12 |
| 3.13.18 | flight | 97.906 | 89.670 | 1.105 | +9.226 | 2.220 | 12/12 |
| 3.13.18 | race | 96.814 | 62.453 | 1.574 | +34.693 | 1.357 | 12/12 |
| 3.13.18 | all | 103.913 | 108.487 | 0.974 | -2.870 | 5.436 | 4/12 |
| 3.15.3 | plain | 33.283 | 34.890 | 0.972 | -0.938 | 1.728 | 4/12 |
| 3.15.3 | import | 90.071 | 37.688 | 2.331 | +50.731 | 0.851 | 12/12 |
| 3.15.3 | fixed | 91.964 | 47.244 | 1.893 | +44.016 | 2.856 | 12/12 |
| 3.15.3 | graph | 93.337 | 45.571 | 2.039 | +47.009 | 0.738 | 12/12 |
| 3.15.3 | adaptive | 92.888 | 50.955 | 1.822 | +41.760 | 0.680 | 12/12 |
| 3.15.3 | flight | 97.242 | 85.996 | 1.158 | +13.506 | 1.867 | 11/12 |
| 3.15.3 | race | 95.829 | 59.664 | 1.616 | +36.306 | 0.848 | 12/12 |
| 3.15.3 | all | 104.523 | 104.367 | 1.008 | +0.798 | 2.163 | 7/12 |
