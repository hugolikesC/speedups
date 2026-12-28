# Does a recipe-specific grouping pay for itself?

Paired **99 of 99** published examples on CPython 3.13.18 and 3.15.3, Darwin arm64. One cycle runs a local and a turnover job per recipe. Custom uses the supplied Boolean feature. Shape uses a common first/last frame comparison. Tuned makes one choice per recipe. Each learns from two training jobs.

Primary comparison is first cycle against Shape, including all tuning. Steady excludes tuning. Local and turnover isolate the two held calls. Times are sums of medians in ms. Ratios divide comparison time by Custom time, so above one favors Custom. GM, extremes and wins/ties/losses use one paired value per recipe before rounding.

| Build | Scope | Compare | N | Base ms | Custom ms | Sum × | GM × | Min × | Max × | W/T/L | Worst slot |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13 | first | Shape | 99 | 4541.01533 | 4535.47751 | 1.0012 | 1.0026 | 0.8914 | 1.0862 | 58/0/41 | W |
| 3.13 | first | Tuned | 99 | 4552.78311 | 4535.47751 | 1.0038 | 1.0031 | 0.8976 | 1.0515 | 61/0/38 | W |
| 3.13 | first | Reference | 99 | 247.56827 | 4535.47751 | 0.0546 | 0.0425 | 0.0069 | 0.1072 | 0/0/99 | C |
| 3.13 | steady | Shape | 99 | 224.67758 | 206.92055 | 1.0858 | 1.0616 | 0.9755 | 1.4954 | 75/0/24 | AV |
| 3.13 | steady | Tuned | 99 | 230.19598 | 206.92055 | 1.1125 | 1.0625 | 0.9756 | 1.6038 | 54/0/45 | AV |
| 3.13 | steady | Reference | 99 | 247.56827 | 206.92055 | 1.1964 | 1.0863 | 0.9721 | 1.9929 | 52/0/47 | F |
| 3.13 | local | Shape | 99 | 93.19985 | 77.42817 | 1.2037 | 1.1403 | 0.9608 | 2.9773 | 74/0/25 | CQ |
| 3.13 | local | Tuned | 99 | 98.62838 | 77.42817 | 1.2738 | 1.1569 | 0.9616 | 4.5249 | 52/0/47 | CQ |
| 3.13 | local | Reference | 99 | 117.24302 | 77.42817 | 1.5142 | 1.2374 | 0.9620 | 5.1742 | 54/0/45 | CE |
| 3.13 | turnover | Shape | 99 | 131.47773 | 129.49238 | 1.0153 | 1.0075 | 0.9682 | 1.3058 | 71/0/28 | AV |
| 3.13 | turnover | Tuned | 99 | 131.56760 | 129.49238 | 1.0160 | 1.0015 | 0.9623 | 1.1394 | 37/0/62 | AA |
| 3.13 | turnover | Reference | 99 | 130.32525 | 129.49238 | 1.0064 | 1.0008 | 0.9625 | 1.4165 | 38/0/61 | F |
| 3.15 | first | Shape | 99 | 4189.80050 | 4194.68356 | 0.9988 | 0.9995 | 0.8140 | 1.0822 | 54/0/45 | M |
| 3.15 | first | Tuned | 99 | 4207.47325 | 4194.68356 | 1.0030 | 1.0016 | 0.8970 | 1.2064 | 56/0/43 | M |
| 3.15 | first | Reference | 99 | 225.29667 | 4194.68356 | 0.0537 | 0.0419 | 0.0062 | 0.1049 | 0/0/99 | C |
| 3.15 | steady | Shape | 99 | 208.83583 | 191.12460 | 1.0927 | 1.0614 | 0.9164 | 1.5258 | 76/0/23 | CS |
| 3.15 | steady | Tuned | 99 | 213.24812 | 191.12460 | 1.1158 | 1.0642 | 0.9196 | 1.5366 | 49/0/50 | CS |
| 3.15 | steady | Reference | 99 | 225.29667 | 191.12460 | 1.1788 | 1.0812 | 0.9264 | 1.6965 | 42/0/57 | CS |
| 3.15 | local | Shape | 99 | 88.69996 | 72.51910 | 1.2231 | 1.1477 | 0.8303 | 3.0603 | 76/0/23 | CS |
| 3.15 | local | Tuned | 99 | 93.36060 | 72.51910 | 1.2874 | 1.1653 | 0.8284 | 3.5102 | 51/1/47 | CS |
| 3.15 | local | Reference | 99 | 106.82618 | 72.51910 | 1.4731 | 1.2290 | 0.8289 | 5.0951 | 49/0/50 | CS |
| 3.15 | turnover | Shape | 99 | 120.13587 | 118.60550 | 1.0129 | 1.0042 | 0.9271 | 1.1365 | 63/0/36 | AV |
| 3.15 | turnover | Tuned | 99 | 119.88752 | 118.60550 | 1.0108 | 0.9993 | 0.9248 | 1.1318 | 32/0/67 | AV |
| 3.15 | turnover | Reference | 99 | 118.47048 | 118.60550 | 0.9989 | 0.9967 | 0.9395 | 1.0832 | 29/0/70 | AN |

## Calibration and projected payback

Total setup includes Fit plus generating and dropping the examples. Ratios use Reference over the listed policy for one cycle, ten cycles or repeated calls after tuning. BE is the first whole cycle repaying all setup in the pooled mix. Never counts recipes with no steady savings. Projections assume fixed costs and an unchanged traffic mix.

| Build | Policy | Fit ms | Setup ms | 1 × | 10 × | Steady × | BE | Never |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13 | Tuned | 3992.27955 | 4322.58713 | 0.0544 | 0.3737 | 1.0755 | 249 | 46 |
| 3.13 | Shape | 3985.02170 | 4316.33774 | 0.0545 | 0.3772 | 1.1019 | 189 | 76 |
| 3.13 | Custom | 3997.13904 | 4328.55696 | 0.0546 | 0.3870 | 1.1964 | 107 | 47 |
| 3.15 | Tuned | 3701.23646 | 3994.22513 | 0.0535 | 0.3677 | 1.0565 | 332 | 56 |
| 3.15 | Shape | 3688.46675 | 3980.96467 | 0.0538 | 0.3712 | 1.0788 | 242 | 79 |
| 3.15 | Custom | 3710.56371 | 4003.55896 | 0.0537 | 0.3809 | 1.1788 | 118 | 57 |

Split counts recipes with two observed training groups. Unseen counts held jobs with an unfamiliar key, which use Reference. The last column counts route disagreements.

| Build | Policy | Split | Held | Unseen | Integrated | Diff vs Shape |
| --- | --- | --- | --- | --- | --- | --- |
| 3.13 | Tuned | 0 | 198 | 0 | 10 | 6 |
| 3.13 | Shape | 19 | 198 | 3 | 14 | 0 |
| 3.13 | Custom | 99 | 198 | 0 | 37 | 31 |
| 3.15 | Tuned | 0 | 198 | 0 | 8 | 4 |
| 3.15 | Shape | 19 | 198 | 3 | 12 | 0 |
| 3.15 | Custom | 99 | 198 | 0 | 37 | 31 |

Two features give the same partition if their labels agree on all four jobs or always invert. Even then, separate calibrations can choose different routes. Changed counts held routes that differ. Ratios divide total Shape by Custom time.

| Build | Partition | Recipes | Held | Changed | First × | Steady × |
| --- | --- | --- | --- | --- | --- | --- |
| 3.13 | same | 12 | 24 | 0 | 0.9841 | 1.0017 |
| 3.13 | different | 87 | 174 | 31 | 1.0040 | 1.0982 |
| 3.15 | same | 12 | 24 | 0 | 0.9989 | 1.0033 |
| 3.15 | different | 87 | 174 | 31 | 0.9988 | 1.1040 |

Each recipe has one fresh test seed. The functions were written for known recipes. No inference about unrelated applications follows from this comparison.

[Plan](PLAN.md) · [Manifest](sources.json) · [Commands](README.md)
