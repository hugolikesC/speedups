# Selecting an implementation for a complete stream

CPython on Darwin arm64. Ratios divide control time by Learned time. Above one favors Learned. The primary comparison is the cost of serving the first four held streams against handwritten Python, including setup.

Hand is an independent implementation outside the selector. Reference, Configured and the explicitly enabled integer and table routes are its candidates. Fixed takes the fastest single candidate over all four held streams in hindsight. A selected route can still beat the selector that invokes it.

## Portable Python

### Setup and decisions

All times are milliseconds. Internal calibration is included in Tune. Total adds Bind, Generate and Tune. An absent group falls back to reference.

| Build | Task | Bind | Generate | Tune | Internal | Total | Group 1 | Group 0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | labels | 0.71988 | 1.02196 | 14.81225 | 13.65837 | 16.55408 | configured | reference |
| 3.13.18 | shipping | 2.01463 | 0.37600 | 40.00454 | 39.99729 | 42.39517 | integers | reference |
| 3.13.18 | restock | 0.01442 | 0.48475 | 66.84592 | 66.84025 | 67.34508 | reference | reference |
| 3.13.18 | events | 0.00808 | 0.80358 | 57.66250 | 57.65700 | 58.47417 | table | table |
| 3.13.18 | dashboard | 0.52017 | 0.22825 | 19.45971 | 19.45463 | 20.20812 | table | table |
| 3.15.3 | labels | 0.79138 | 1.02292 | 16.30542 | 14.99321 | 18.11971 | configured | reference |
| 3.15.3 | shipping | 2.02933 | 0.35171 | 38.78771 | 38.78075 | 41.16875 | integers | reference |
| 3.15.3 | restock | 0.01321 | 0.28892 | 60.35592 | 60.35075 | 60.65804 | reference | reference |
| 3.15.3 | events | 0.00850 | 0.69558 | 52.33642 | 52.33008 | 53.04050 | table | table |
| 3.15.3 | dashboard | 0.67121 | 0.21100 | 17.81225 | 17.80696 | 18.69446 | table | table |

### Paying for the first four jobs

The three time columns exclude setup. First ratios include setup. BE gives the first whole four-job cycle at or below control cost, assuming identical future medians. Ready BE assumes calibration samples already exist and compares to Hand. Never indicates no positive steady saving in this mix.

| Build | Task | Fixed | Hand | Fixed ms | Learned | First Hand × | First Fixed × | BE Hand | BE Fixed | Ready BE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | labels | reference | 1.01808 | 1.14667 | 0.83492 | 0.059 | 0.107 | 91 | 51 | 85 |
| 3.13.18 | shipping | reference | 0.59108 | 1.17544 | 0.92673 | 0.014 | 0.074 | never | 163 | never |
| 3.13.18 | restock | reference | 1.07504 | 1.72717 | 1.72944 | 0.016 | 0.025 | never | never | never |
| 3.13.18 | events | table | 0.36654 | 0.77212 | 0.74198 | 0.006 | 0.013 | never | 1940 | never |
| 3.13.18 | dashboard | table | 0.47177 | 0.78427 | 0.78660 | 0.022 | 0.062 | never | never | never |
| 3.15.3 | labels | reference | 1.07046 | 1.19715 | 0.85635 | 0.056 | 0.105 | 85 | 51 | 80 |
| 3.15.3 | shipping | reference | 0.54292 | 1.03646 | 0.84006 | 0.013 | 0.073 | never | 200 | never |
| 3.15.3 | restock | reference | 1.01235 | 1.49494 | 1.49275 | 0.016 | 0.024 | never | 27718 | never |
| 3.15.3 | events | table | 0.38960 | 0.51037 | 0.51323 | 0.007 | 0.010 | never | never | never |
| 3.15.3 | dashboard | table | 0.47985 | 0.69215 | 0.70292 | 0.025 | 0.070 | never | never | never |

### After setup

GM weights held jobs equally. Sum divides totals. Integer and table comparisons include only explicitly eligible tasks. W/T/L counts unrounded wins, ties and losses.

| Build | Load | Control | N | Control ms | Learned ms | Sum × | GM × | Min × | Max × | W/T/L | Lowest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | both | hand | 20 | 3.52252 | 5.01967 | 0.702 | 0.697 | 0.490 | 2.089 | 2/0/18 | events/97745083/local |
| 3.13.18 | both | reference | 20 | 7.90252 | 5.01967 | 1.574 | 1.556 | 0.991 | 3.986 | 14/0/6 | restock/97745083/local |
| 3.13.18 | both | configured | 20 | 8.58725 | 5.01967 | 1.711 | 1.631 | 1.030 | 2.355 | 20/0/0 | labels/32573461/local |
| 3.13.18 | both | integers | 12 | 6.38731 | 3.44277 | 1.855 | 1.544 | 0.988 | 3.011 | 10/0/2 | shipping/97745083/local |
| 3.13.18 | both | table | 12 | 6.36917 | 3.25802 | 1.955 | 1.418 | 0.987 | 3.142 | 9/0/3 | dashboard/97745083/local |
| 3.13.18 | both | fixed | 20 | 5.60567 | 5.01967 | 1.117 | 1.156 | 0.987 | 2.383 | 11/0/9 | dashboard/97745083/local |
| 3.13.18 | local | hand | 10 | 1.73394 | 2.16206 | 0.802 | 0.806 | 0.490 | 2.089 | 2/0/8 | events/97745083/local |
| 3.13.18 | local | reference | 10 | 3.88865 | 2.16206 | 1.799 | 1.790 | 0.991 | 3.986 | 9/0/1 | restock/97745083/local |
| 3.13.18 | local | configured | 10 | 3.42165 | 2.16206 | 1.583 | 1.444 | 1.030 | 2.350 | 10/0/0 | labels/32573461/local |
| 3.13.18 | local | integers | 6 | 1.89794 | 1.53738 | 1.235 | 1.151 | 0.988 | 1.396 | 4/0/2 | shipping/97745083/local |
| 3.13.18 | local | table | 6 | 2.77727 | 1.59021 | 1.746 | 1.357 | 0.987 | 2.438 | 5/0/1 | dashboard/97745083/local |
| 3.13.18 | local | fixed | 10 | 2.73929 | 2.16206 | 1.267 | 1.329 | 0.987 | 2.383 | 8/0/2 | dashboard/97745083/local |
| 3.13.18 | churn | hand | 10 | 1.78858 | 2.85761 | 0.626 | 0.602 | 0.491 | 0.909 | 0/0/10 | shipping/97745083/churn |
| 3.13.18 | churn | reference | 10 | 4.01387 | 2.85761 | 1.405 | 1.354 | 0.991 | 3.969 | 5/0/5 | restock/32573461/churn |
| 3.13.18 | churn | configured | 10 | 5.16561 | 2.85761 | 1.808 | 1.843 | 1.616 | 2.355 | 10/0/0 | labels/97745083/churn |
| 3.13.18 | churn | integers | 6 | 4.48937 | 1.90540 | 2.356 | 2.072 | 1.215 | 3.011 | 6/0/0 | dashboard/32573461/churn |
| 3.13.18 | churn | table | 6 | 3.59190 | 1.66781 | 2.154 | 1.481 | 0.993 | 3.142 | 4/0/2 | dashboard/32573461/churn |
| 3.13.18 | churn | fixed | 10 | 2.86638 | 2.85761 | 1.003 | 1.006 | 0.991 | 1.046 | 3/0/7 | restock/32573461/churn |
| 3.15.3 | both | hand | 20 | 3.49519 | 4.40531 | 0.793 | 0.801 | 0.510 | 2.283 | 2/0/18 | shipping/32573461/churn |
| 3.15.3 | both | reference | 20 | 7.36610 | 4.40531 | 1.672 | 1.677 | 0.987 | 5.417 | 15/0/5 | restock/97745083/churn |
| 3.15.3 | both | configured | 20 | 7.80292 | 4.40531 | 1.771 | 1.708 | 0.977 | 2.710 | 18/0/2 | labels/97745083/local |
| 3.15.3 | both | integers | 12 | 5.75402 | 3.03573 | 1.895 | 1.567 | 0.983 | 3.198 | 10/0/2 | shipping/97745083/local |
| 3.15.3 | both | table | 12 | 5.83704 | 2.70890 | 2.155 | 1.442 | 0.977 | 3.516 | 5/0/7 | dashboard/97745083/local |
| 3.15.3 | both | fixed | 20 | 4.93106 | 4.40531 | 1.119 | 1.145 | 0.977 | 2.564 | 8/0/12 | dashboard/97745083/local |
| 3.15.3 | local | hand | 10 | 1.72827 | 1.86290 | 0.928 | 0.935 | 0.682 | 2.283 | 2/0/8 | dashboard/97745083/local |
| 3.15.3 | local | reference | 10 | 3.62285 | 1.86290 | 1.945 | 1.937 | 1.010 | 5.417 | 10/0/0 | restock/32573461/local |
| 3.15.3 | local | configured | 10 | 3.01344 | 1.86290 | 1.618 | 1.493 | 0.977 | 2.696 | 8/0/2 | labels/97745083/local |
| 3.15.3 | local | integers | 6 | 1.64817 | 1.37000 | 1.203 | 1.139 | 0.983 | 1.356 | 4/0/2 | shipping/97745083/local |
| 3.15.3 | local | table | 6 | 2.52723 | 1.32306 | 1.910 | 1.380 | 0.977 | 2.691 | 3/0/3 | dashboard/97745083/local |
| 3.15.3 | local | fixed | 10 | 2.40937 | 1.86290 | 1.293 | 1.322 | 0.977 | 2.564 | 7/0/3 | dashboard/97745083/local |
| 3.15.3 | churn | hand | 10 | 1.76692 | 2.54242 | 0.695 | 0.687 | 0.510 | 0.899 | 0/0/10 | shipping/32573461/churn |
| 3.15.3 | churn | reference | 10 | 3.74325 | 2.54242 | 1.472 | 1.453 | 0.987 | 5.413 | 5/0/5 | restock/97745083/churn |
| 3.15.3 | churn | configured | 10 | 4.78948 | 2.54242 | 1.884 | 1.953 | 1.574 | 2.710 | 10/0/0 | labels/97745083/churn |
| 3.15.3 | churn | integers | 6 | 4.10585 | 1.66573 | 2.465 | 2.156 | 1.238 | 3.198 | 6/0/0 | dashboard/32573461/churn |
| 3.15.3 | churn | table | 6 | 3.30981 | 1.38583 | 2.388 | 1.508 | 0.981 | 3.516 | 2/0/4 | dashboard/97745083/churn |
| 3.15.3 | churn | fixed | 10 | 2.52169 | 2.54242 | 0.992 | 0.991 | 0.981 | 1.001 | 1/0/9 | dashboard/97745083/churn |

### Every held stream

G is the feature. Route is the selector's choice. The last column lists all measured competitors that finished faster than Learned on this job.

| Build | Task / seed | Load | G | Route | Hand | Reference | Configured | Integers | Table | Learned | Hand × | Fixed × | Faster |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | labels/32573461 | local | 1 | configured | 0.24594 | 0.27921 | 0.13873 | — | — | 0.13467 | 1.826 | 2.073 | — |
| 3.13.18 | labels/32573461 | churn | 0 | reference | 0.27294 | 0.30333 | 0.49717 | — | — | 0.30012 | 0.909 | 1.011 | hand |
| 3.13.18 | labels/97745083 | local | 1 | configured | 0.24888 | 0.28392 | 0.12727 | — | — | 0.11915 | 2.089 | 2.383 | — |
| 3.13.18 | labels/97745083 | churn | 0 | reference | 0.25033 | 0.28021 | 0.45398 | — | — | 0.28098 | 0.891 | 0.997 | hand, reference |
| 3.13.18 | shipping/32573461 | local | 1 | integers | 0.14590 | 0.28177 | 0.16981 | 0.15538 | — | 0.15708 | 0.929 | 1.794 | hand, integers |
| 3.13.18 | shipping/32573461 | churn | 0 | reference | 0.14977 | 0.30275 | 0.57402 | 0.91698 | — | 0.30454 | 0.492 | 0.994 | hand, reference |
| 3.13.18 | shipping/97745083 | local | 1 | integers | 0.14606 | 0.28850 | 0.17758 | 0.15908 | — | 0.16096 | 0.907 | 1.792 | hand, integers |
| 3.13.18 | shipping/97745083 | churn | 0 | reference | 0.14935 | 0.30242 | 0.57625 | 0.90660 | — | 0.30415 | 0.491 | 0.994 | hand, reference |
| 3.13.18 | restock/32573461 | local | 1 | reference | 0.26246 | 0.41883 | 0.70323 | 0.57604 | 1.00579 | 0.41256 | 0.636 | 1.015 | hand |
| 3.13.18 | restock/32573461 | churn | 0 | reference | 0.27394 | 0.44600 | 0.74398 | 1.08875 | 1.40025 | 0.45015 | 0.609 | 0.991 | hand, reference |
| 3.13.18 | restock/97745083 | local | 1 | reference | 0.26752 | 0.41500 | 0.69912 | 0.57533 | 0.99942 | 0.41888 | 0.639 | 0.991 | hand, reference |
| 3.13.18 | restock/97745083 | churn | 0 | reference | 0.27112 | 0.44733 | 0.74356 | 1.08858 | 1.40731 | 0.44785 | 0.605 | 0.999 | hand, reference |
| 3.13.18 | events/32573461 | local | 1 | table | 0.09192 | 0.73600 | 0.43385 | — | 0.19352 | 0.18465 | 0.498 | 1.048 | hand |
| 3.13.18 | events/32573461 | churn | 0 | table | 0.09158 | 0.73500 | 0.43606 | — | 0.19369 | 0.18519 | 0.495 | 1.046 | hand |
| 3.13.18 | events/97745083 | local | 1 | table | 0.09131 | 0.73681 | 0.43385 | — | 0.19133 | 0.18623 | 0.490 | 1.027 | hand |
| 3.13.18 | events/97745083 | churn | 0 | table | 0.09173 | 0.73692 | 0.43662 | — | 0.19358 | 0.18592 | 0.493 | 1.041 | hand |
| 3.13.18 | dashboard/32573461 | local | 1 | table | 0.11729 | 0.22383 | 0.26652 | 0.21510 | 0.19440 | 0.19258 | 0.609 | 1.009 | hand |
| 3.13.18 | dashboard/32573461 | churn | 0 | table | 0.11802 | 0.23092 | 0.36433 | 0.24263 | 0.19827 | 0.19971 | 0.591 | 0.993 | hand, table |
| 3.13.18 | dashboard/97745083 | local | 1 | table | 0.11667 | 0.22477 | 0.27167 | 0.21700 | 0.19281 | 0.19531 | 0.597 | 0.987 | hand, table |
| 3.13.18 | dashboard/97745083 | churn | 0 | table | 0.11979 | 0.22900 | 0.33963 | 0.24583 | 0.19879 | 0.19900 | 0.602 | 0.999 | hand, table |
| 3.15.3 | labels/32573461 | local | 1 | configured | 0.24613 | 0.27627 | 0.11835 | — | — | 0.11858 | 2.076 | 2.330 | configured |
| 3.15.3 | labels/32573461 | churn | 0 | reference | 0.27713 | 0.30850 | 0.48633 | — | — | 0.30823 | 0.899 | 1.001 | hand |
| 3.15.3 | labels/97745083 | local | 1 | configured | 0.27023 | 0.30348 | 0.11560 | — | — | 0.11838 | 2.283 | 2.564 | configured |
| 3.15.3 | labels/97745083 | churn | 0 | reference | 0.27698 | 0.30890 | 0.48973 | — | — | 0.31117 | 0.890 | 0.993 | hand, reference |
| 3.15.3 | shipping/32573461 | local | 1 | integers | 0.13252 | 0.24950 | 0.16944 | 0.14840 | — | 0.15021 | 0.882 | 1.661 | hand, integers |
| 3.15.3 | shipping/32573461 | churn | 0 | reference | 0.13719 | 0.26677 | 0.56196 | 0.86075 | — | 0.26913 | 0.510 | 0.991 | hand, reference |
| 3.15.3 | shipping/97745083 | local | 1 | integers | 0.13560 | 0.25488 | 0.17529 | 0.15013 | — | 0.15267 | 0.888 | 1.669 | hand, integers |
| 3.15.3 | shipping/97745083 | churn | 0 | reference | 0.13760 | 0.26531 | 0.56173 | 0.85731 | — | 0.26806 | 0.513 | 0.990 | hand, reference |
| 3.15.3 | restock/32573461 | local | 1 | reference | 0.24592 | 0.35696 | 0.62927 | 0.46115 | 0.95098 | 0.35340 | 0.696 | 1.010 | hand |
| 3.15.3 | restock/32573461 | churn | 0 | reference | 0.24965 | 0.38177 | 0.66729 | 0.96750 | 1.33794 | 0.38292 | 0.652 | 0.997 | hand, reference |
| 3.15.3 | restock/97745083 | local | 1 | reference | 0.26550 | 0.37338 | 0.63183 | 0.49956 | 0.98133 | 0.36846 | 0.721 | 1.013 | hand |
| 3.15.3 | restock/97745083 | churn | 0 | reference | 0.25129 | 0.38283 | 0.66706 | 0.97577 | 1.36427 | 0.38798 | 0.648 | 0.987 | hand, reference |
| 3.15.3 | events/32573461 | local | 1 | table | 0.09758 | 0.69437 | 0.34410 | — | 0.12840 | 0.12819 | 0.761 | 1.002 | hand |
| 3.15.3 | events/32573461 | churn | 0 | table | 0.09733 | 0.69896 | 0.34998 | — | 0.12785 | 0.12919 | 0.753 | 0.990 | hand, table |
| 3.15.3 | events/97745083 | local | 1 | table | 0.09715 | 0.69196 | 0.34446 | — | 0.12669 | 0.12775 | 0.760 | 0.992 | hand, table |
| 3.15.3 | events/97745083 | churn | 0 | table | 0.09754 | 0.69346 | 0.34710 | — | 0.12744 | 0.12810 | 0.761 | 0.995 | hand, table |
| 3.15.3 | dashboard/32573461 | local | 1 | table | 0.11906 | 0.21200 | 0.24031 | 0.19283 | 0.16998 | 0.17137 | 0.695 | 0.992 | hand, table |
| 3.15.3 | dashboard/32573461 | churn | 0 | table | 0.12012 | 0.21658 | 0.33967 | 0.22069 | 0.17631 | 0.17825 | 0.674 | 0.989 | hand, table |
| 3.15.3 | dashboard/97745083 | local | 1 | table | 0.11858 | 0.21006 | 0.24477 | 0.19610 | 0.16985 | 0.17390 | 0.682 | 0.977 | hand, table |
| 3.15.3 | dashboard/97745083 | churn | 0 | table | 0.12208 | 0.22017 | 0.31862 | 0.22383 | 0.17600 | 0.17940 | 0.681 | 0.981 | hand, table |

## With native integer programs

Only integer-enabled tasks repeat here. Build and load are outside the stream costs. These comparisons are paired within the section.

| Build | Compile ms | Load ms | Bytes |
| --- | --- | --- | --- |
| 3.13.18 | 249.65025 | 242.04183 | 54688 |
| 3.15.3 | 232.76663 | 29.68179 | 54688 |

### Setup and decisions

All times are milliseconds. Internal calibration is included in Tune. Total adds Bind, Generate and Tune. An absent group falls back to reference.

| Build | Task | Bind | Generate | Tune | Internal | Total | Group 1 | Group 0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | shipping | 0.09312 | 1.33158 | 58.65271 | 58.61962 | 60.07742 | integers | reference |
| 3.13.18 | restock | 0.01242 | 0.46579 | 54.12704 | 54.11992 | 54.60525 | integers | integers |
| 3.13.18 | dashboard | 0.02571 | 0.25083 | 17.51412 | 17.50904 | 17.79067 | integers | integers |
| 3.15.3 | shipping | 0.02254 | 0.42812 | 30.75492 | 30.74750 | 31.20558 | integers | reference |
| 3.15.3 | restock | 0.01067 | 0.28463 | 49.08550 | 49.07988 | 49.38079 | integers | integers |
| 3.15.3 | dashboard | 0.02550 | 0.21779 | 15.75967 | 15.75442 | 16.00296 | integers | integers |

### Paying for the first four jobs

The three time columns exclude setup. First ratios include setup. BE gives the first whole four-job cycle at or below control cost, assuming identical future medians. Ready BE assumes calibration samples already exist and compares to Hand. Never indicates no positive steady saving in this mix.

| Build | Task | Fixed | Hand | Fixed ms | Learned | First Hand × | First Fixed × | BE Hand | BE Fixed | Ready BE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | shipping | integers | 0.60700 | 0.75979 | 0.69896 | 0.010 | 0.014 | never | 987 | never |
| 3.13.18 | restock | integers | 1.07446 | 1.29290 | 1.30025 | 0.019 | 0.023 | never | never | never |
| 3.13.18 | dashboard | integers | 0.46790 | 0.51929 | 0.52431 | 0.026 | 0.030 | never | never | never |
| 3.15.3 | shipping | integers | 0.54129 | 0.70835 | 0.62379 | 0.017 | 0.023 | never | 369 | never |
| 3.15.3 | restock | integers | 0.99912 | 1.07652 | 1.07702 | 0.020 | 0.022 | never | never | never |
| 3.15.3 | dashboard | integers | 0.47817 | 0.44340 | 0.44702 | 0.029 | 0.029 | 514 | never | 507 |

### After setup

GM weights held jobs equally. Sum divides totals. Integer and table comparisons include only explicitly eligible tasks. W/T/L counts unrounded wins, ties and losses.

| Build | Load | Control | N | Control ms | Learned ms | Sum × | GM × | Min × | Max × | W/T/L | Lowest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | both | hand | 12 | 2.14935 | 2.52352 | 0.852 | 1.001 | 0.488 | 3.518 | 4/0/8 | shipping/32573461/churn |
| 3.13.18 | both | reference | 12 | 3.85658 | 2.52352 | 1.528 | 1.847 | 0.997 | 6.761 | 10/0/2 | shipping/97745083/churn |
| 3.13.18 | both | configured | 12 | 5.66296 | 2.52352 | 2.244 | 2.480 | 1.692 | 4.067 | 12/0/0 | restock/32573461/churn |
| 3.13.18 | both | integers | 12 | 2.57198 | 2.52352 | 1.019 | 1.005 | 0.952 | 1.108 | 3/0/9 | shipping/97745083/local |
| 3.13.18 | both | table | 8 | 5.60648 | 1.82456 | 3.073 | 2.415 | 1.414 | 4.445 | 8/0/0 | dashboard/32573461/churn |
| 3.13.18 | both | fixed | 12 | 2.57198 | 2.52352 | 1.019 | 1.005 | 0.952 | 1.108 | 3/0/9 | shipping/97745083/local |
| 3.13.18 | local | hand | 6 | 1.06910 | 0.78190 | 1.367 | 1.569 | 0.962 | 3.518 | 4/0/2 | dashboard/97745083/local |
| 3.13.18 | local | reference | 6 | 1.88148 | 0.78190 | 2.406 | 2.841 | 1.828 | 6.761 | 6/0/0 | restock/32573461/local |
| 3.13.18 | local | configured | 6 | 2.31135 | 0.78190 | 2.956 | 3.045 | 2.271 | 4.067 | 6/0/0 | dashboard/32573461/local |
| 3.13.18 | local | integers | 6 | 0.76994 | 0.78190 | 0.985 | 0.979 | 0.952 | 0.993 | 0/0/6 | shipping/97745083/local |
| 3.13.18 | local | table | 4 | 2.40115 | 0.69108 | 3.474 | 2.694 | 1.625 | 4.445 | 4/0/0 | dashboard/97745083/local |
| 3.13.18 | local | fixed | 6 | 0.76994 | 0.78190 | 0.985 | 0.979 | 0.952 | 0.993 | 0/0/6 | shipping/97745083/local |
| 3.13.18 | churn | hand | 6 | 1.08025 | 1.74163 | 0.620 | 0.639 | 0.488 | 0.824 | 0/0/6 | shipping/32573461/churn |
| 3.13.18 | churn | reference | 6 | 1.97510 | 1.74163 | 1.134 | 1.201 | 0.997 | 1.638 | 4/0/2 | shipping/97745083/churn |
| 3.13.18 | churn | configured | 6 | 3.35160 | 1.74163 | 1.924 | 2.021 | 1.692 | 2.561 | 6/0/0 | restock/32573461/churn |
| 3.13.18 | churn | integers | 6 | 1.80204 | 1.74163 | 1.035 | 1.031 | 0.991 | 1.108 | 3/0/3 | dashboard/32573461/churn |
| 3.13.18 | churn | table | 4 | 3.20533 | 1.13348 | 2.828 | 2.164 | 1.414 | 3.474 | 4/0/0 | dashboard/32573461/churn |
| 3.13.18 | churn | fixed | 6 | 1.80204 | 1.74163 | 1.035 | 1.031 | 0.991 | 1.108 | 3/0/3 | dashboard/32573461/churn |
| 3.15.3 | both | hand | 12 | 2.01858 | 2.14783 | 0.940 | 1.096 | 0.508 | 3.044 | 6/0/6 | shipping/32573461/churn |
| 3.15.3 | both | reference | 12 | 3.38719 | 2.14783 | 1.577 | 1.889 | 0.984 | 5.719 | 10/0/2 | shipping/32573461/churn |
| 3.15.3 | both | configured | 12 | 5.18008 | 2.14783 | 2.412 | 2.640 | 1.768 | 3.940 | 12/0/0 | restock/32573461/churn |
| 3.15.3 | both | integers | 12 | 2.22827 | 2.14783 | 1.037 | 1.015 | 0.950 | 1.170 | 6/0/6 | shipping/97745083/local |
| 3.15.3 | both | table | 8 | 5.27556 | 1.52404 | 3.462 | 2.656 | 1.426 | 5.259 | 8/0/0 | dashboard/97745083/churn |
| 3.15.3 | both | fixed | 12 | 2.22827 | 2.14783 | 1.037 | 1.015 | 0.950 | 1.170 | 6/0/6 | shipping/97745083/local |
| 3.15.3 | local | hand | 6 | 1.00714 | 0.65058 | 1.548 | 1.713 | 1.194 | 3.044 | 6/0/0 | dashboard/97745083/local |
| 3.15.3 | local | reference | 6 | 1.64754 | 0.65058 | 2.532 | 2.891 | 1.977 | 5.719 | 6/0/0 | restock/97745083/local |
| 3.15.3 | local | configured | 6 | 2.08369 | 0.65058 | 3.203 | 3.210 | 2.468 | 3.940 | 6/0/0 | dashboard/32573461/local |
| 3.15.3 | local | integers | 6 | 0.64227 | 0.65058 | 0.987 | 0.979 | 0.950 | 1.002 | 1/0/5 | shipping/97745083/local |
| 3.15.3 | local | table | 4 | 2.26477 | 0.56250 | 4.026 | 3.039 | 1.757 | 5.259 | 4/0/0 | dashboard/97745083/local |
| 3.15.3 | local | fixed | 6 | 0.64227 | 0.65058 | 0.987 | 0.979 | 0.950 | 1.002 | 1/0/5 | shipping/97745083/local |
| 3.15.3 | churn | hand | 6 | 1.01144 | 1.49725 | 0.676 | 0.701 | 0.508 | 0.966 | 0/0/6 | shipping/32573461/churn |
| 3.15.3 | churn | reference | 6 | 1.73965 | 1.49725 | 1.162 | 1.234 | 0.984 | 1.768 | 4/0/2 | shipping/32573461/churn |
| 3.15.3 | churn | configured | 6 | 3.09640 | 1.49725 | 2.068 | 2.172 | 1.768 | 2.769 | 6/0/0 | restock/32573461/churn |
| 3.15.3 | churn | integers | 6 | 1.58600 | 1.49725 | 1.059 | 1.051 | 0.990 | 1.170 | 5/0/1 | dashboard/32573461/churn |
| 3.15.3 | churn | table | 4 | 3.01079 | 0.96154 | 3.131 | 2.322 | 1.426 | 3.916 | 4/0/0 | dashboard/97745083/churn |
| 3.15.3 | churn | fixed | 6 | 1.58600 | 1.49725 | 1.059 | 1.051 | 0.990 | 1.170 | 5/0/1 | dashboard/32573461/churn |

### Every held stream

G is the feature. Route is the selector's choice. The last column lists all measured competitors that finished faster than Learned on this job.

| Build | Task / seed | Load | G | Route | Hand | Reference | Configured | Integers | Table | Learned | Hand × | Fixed × | Faster |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | shipping/32573461 | local | 1 | integers | 0.15837 | 0.30440 | 0.18308 | 0.04377 | — | 0.04502 | 3.518 | 0.972 | integers |
| 3.13.18 | shipping/32573461 | churn | 0 | reference | 0.14952 | 0.30612 | 0.57567 | 0.33781 | — | 0.30613 | 0.488 | 1.104 | hand, reference |
| 3.13.18 | shipping/97745083 | local | 1 | integers | 0.14979 | 0.29298 | 0.18050 | 0.04358 | — | 0.04579 | 3.271 | 0.952 | integers |
| 3.13.18 | shipping/97745083 | churn | 0 | reference | 0.14931 | 0.30100 | 0.57129 | 0.33463 | — | 0.30202 | 0.494 | 1.108 | hand, reference |
| 3.13.18 | restock/32573461 | local | 1 | integers | 0.26290 | 0.41531 | 0.70710 | 0.22360 | 1.00667 | 0.22723 | 1.157 | 0.984 | integers |
| 3.13.18 | restock/32573461 | churn | 0 | integers | 0.27265 | 0.44942 | 0.75035 | 0.44427 | 1.39890 | 0.44348 | 0.615 | 1.002 | hand |
| 3.13.18 | restock/97745083 | local | 1 | integers | 0.26635 | 0.41825 | 0.70142 | 0.22475 | 1.00615 | 0.22637 | 1.177 | 0.993 | integers |
| 3.13.18 | restock/97745083 | churn | 0 | integers | 0.27256 | 0.45094 | 0.74381 | 0.40027 | 1.40056 | 0.40317 | 0.676 | 0.993 | hand, integers |
| 3.13.18 | dashboard/32573461 | local | 1 | integers | 0.11617 | 0.22487 | 0.26665 | 0.11650 | 0.19331 | 0.11744 | 0.989 | 0.992 | hand, integers |
| 3.13.18 | dashboard/32573461 | churn | 0 | integers | 0.11733 | 0.23369 | 0.36529 | 0.14135 | 0.20167 | 0.14263 | 0.823 | 0.991 | hand, integers |
| 3.13.18 | dashboard/97745083 | local | 1 | integers | 0.11552 | 0.22567 | 0.27260 | 0.11773 | 0.19502 | 0.12004 | 0.962 | 0.981 | hand, integers |
| 3.13.18 | dashboard/97745083 | churn | 0 | integers | 0.11887 | 0.23394 | 0.34519 | 0.14371 | 0.20421 | 0.14421 | 0.824 | 0.997 | hand, integers |
| 3.15.3 | shipping/32573461 | local | 1 | integers | 0.13212 | 0.24738 | 0.16748 | 0.04179 | — | 0.04350 | 3.037 | 0.961 | integers |
| 3.15.3 | shipping/32573461 | churn | 0 | reference | 0.13667 | 0.26469 | 0.55450 | 0.31200 | — | 0.26894 | 0.508 | 1.160 | hand, reference |
| 3.15.3 | shipping/97745083 | local | 1 | integers | 0.13571 | 0.25498 | 0.17565 | 0.04238 | — | 0.04458 | 3.044 | 0.950 | integers |
| 3.15.3 | shipping/97745083 | churn | 0 | reference | 0.13679 | 0.26583 | 0.55735 | 0.31219 | — | 0.26677 | 0.513 | 1.170 | hand, reference |
| 3.15.3 | restock/32573461 | local | 1 | integers | 0.24944 | 0.36417 | 0.63054 | 0.18144 | 0.95856 | 0.18365 | 1.358 | 0.988 | integers |
| 3.15.3 | restock/32573461 | churn | 0 | integers | 0.24890 | 0.38602 | 0.65954 | 0.37365 | 1.32619 | 0.37310 | 0.667 | 1.001 | hand |
| 3.15.3 | restock/97745083 | local | 1 | integers | 0.25346 | 0.36100 | 0.62319 | 0.18298 | 0.96017 | 0.18258 | 1.388 | 1.002 | — |
| 3.15.3 | restock/97745083 | churn | 0 | integers | 0.24733 | 0.38402 | 0.65779 | 0.33846 | 1.32227 | 0.33769 | 0.732 | 1.002 | hand |
| 3.15.3 | dashboard/32573461 | local | 1 | integers | 0.11848 | 0.20965 | 0.24056 | 0.09613 | 0.17240 | 0.09746 | 1.216 | 0.986 | integers |
| 3.15.3 | dashboard/32573461 | churn | 0 | integers | 0.11944 | 0.21956 | 0.34387 | 0.12294 | 0.18183 | 0.12417 | 0.962 | 0.990 | hand, integers |
| 3.15.3 | dashboard/97745083 | local | 1 | integers | 0.11794 | 0.21037 | 0.24627 | 0.09756 | 0.17365 | 0.09881 | 1.194 | 0.987 | integers |
| 3.15.3 | dashboard/97745083 | churn | 0 | integers | 0.12231 | 0.21952 | 0.32333 | 0.12677 | 0.18050 | 0.12658 | 0.966 | 1.001 | hand |

Synthetic local and churn jobs test the declared tasks. First and last frames are available together. Small differences can reflect noise. [Plan](PLAN.md) · [Reproduction](README.md) · [Lock](sources.json)
