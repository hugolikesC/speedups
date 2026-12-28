# Giving the learner the handwritten job

H calls the handwritten function directly. O tunes the original routes. B tunes with H as its reference. Compare H/B for the first four jobs including setup. Above one favors B. O/B isolates the effect of changing the reference.

Pair OB trains O first. Pair BO repeats the same jobs with B trained first. Read these as two ordered repeats. The programs and data are shared. Held execution order is balanced separately within each pair.

## Portable Python

### Pair totals

First counts four-job application cycles with setup. Steady counts individual jobs after setup. Local and churn split those same jobs. Each comparison gives the ratio of sums, geometric mean and unrounded wins/ties/losses for the denominator.

| Python | Pair | Scope | N | H/B | GM | W/T/L | O/B | GM | W/T/L | H/O | GM | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | first | 5 | 0.020 | 0.021 | 0/0/5 | 1.211 | 1.205 | 5/0/0 | 0.017 | 0.017 | 0/0/5 |
| 3.13.18 | OB | steady | 20 | 1.085 | 1.074 | 6/0/14 | 1.556 | 1.560 | 18/0/2 | 0.697 | 0.688 | 2/0/18 |
| 3.13.18 | OB | local | 10 | 1.191 | 1.158 | 3/0/7 | 1.472 | 1.436 | 8/0/2 | 0.809 | 0.806 | 2/0/8 |
| 3.13.18 | OB | churn | 10 | 0.998 | 0.996 | 3/0/7 | 1.625 | 1.695 | 10/0/0 | 0.614 | 0.588 | 0/0/10 |
| 3.13.18 | BO | first | 5 | 0.020 | 0.021 | 0/0/5 | 1.177 | 1.161 | 5/0/0 | 0.017 | 0.018 | 0/0/5 |
| 3.13.18 | BO | steady | 20 | 1.086 | 1.074 | 3/0/17 | 1.554 | 1.559 | 19/0/1 | 0.699 | 0.689 | 2/0/18 |
| 3.13.18 | BO | local | 10 | 1.196 | 1.161 | 2/0/8 | 1.477 | 1.442 | 9/0/1 | 0.809 | 0.805 | 2/0/8 |
| 3.13.18 | BO | churn | 10 | 0.995 | 0.993 | 1/0/9 | 1.616 | 1.686 | 10/0/0 | 0.616 | 0.589 | 0/0/10 |
| 3.15.3 | OB | first | 5 | 0.022 | 0.022 | 0/0/5 | 1.217 | 1.214 | 5/0/0 | 0.018 | 0.018 | 0/0/5 |
| 3.15.3 | OB | steady | 20 | 1.094 | 1.079 | 3/0/17 | 1.391 | 1.369 | 19/0/1 | 0.786 | 0.788 | 2/0/18 |
| 3.15.3 | OB | local | 10 | 1.219 | 1.173 | 2/0/8 | 1.312 | 1.269 | 9/0/1 | 0.930 | 0.924 | 2/0/8 |
| 3.15.3 | OB | churn | 10 | 0.992 | 0.992 | 1/0/9 | 1.456 | 1.476 | 10/0/0 | 0.681 | 0.672 | 0/0/10 |
| 3.15.3 | BO | first | 5 | 0.022 | 0.022 | 0/0/5 | 1.175 | 1.155 | 5/0/0 | 0.018 | 0.019 | 0/0/5 |
| 3.15.3 | BO | steady | 20 | 1.094 | 1.080 | 5/0/15 | 1.436 | 1.416 | 18/0/2 | 0.762 | 0.763 | 2/0/18 |
| 3.15.3 | BO | local | 10 | 1.213 | 1.171 | 2/0/8 | 1.314 | 1.271 | 8/0/2 | 0.923 | 0.921 | 2/0/8 |
| 3.15.3 | BO | churn | 10 | 0.997 | 0.996 | 3/0/7 | 1.535 | 1.577 | 10/0/0 | 0.650 | 0.632 | 0/0/10 |

### Four jobs including setup

The inequality columns show all projected positive cycle counts at which the named plan costs at most its comparator. This assumes the same job mix and medians indefinitely. An initial saving can expire.

| Python | Pair | Task | H ms | O ms | B ms | H/B | O/B | H/O | B ≤ H | B ≤ O | O ≤ H | Faster than B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | labels | 1.07227 | 18.12888 | 15.82048 | 0.068 | 1.146 | 0.059 | ≥53 | all | ≥79 | H |
| 3.13.18 | OB | shipping | 0.58908 | 43.26152 | 36.66988 | 0.016 | 1.180 | 0.014 | never | all | never | H |
| 3.13.18 | OB | restock | 1.03385 | 68.40917 | 62.74535 | 0.016 | 1.090 | 0.015 | never | all | never | H |
| 3.13.18 | OB | events | 0.36350 | 59.32327 | 40.36346 | 0.009 | 1.470 | 0.006 | never | all | never | H |
| 3.13.18 | OB | dashboard | 0.45225 | 21.06792 | 17.99685 | 0.025 | 1.171 | 0.021 | never | all | never | H |
| 3.13.18 | BO | labels | 1.08085 | 16.37542 | 15.37808 | 0.070 | 1.065 | 0.066 | ≥50 | all | ≥67 | H |
| 3.13.18 | BO | shipping | 0.58398 | 40.98156 | 36.67927 | 0.016 | 1.117 | 0.014 | never | all | never | H |
| 3.13.18 | BO | restock | 1.03285 | 66.58713 | 62.76552 | 0.016 | 1.061 | 0.016 | never | all | never | H |
| 3.13.18 | BO | events | 0.36338 | 59.19375 | 40.18900 | 0.009 | 1.473 | 0.006 | never | all | never | H |
| 3.13.18 | BO | dashboard | 0.45208 | 20.37288 | 17.95381 | 0.025 | 1.135 | 0.022 | never | all | never | H |
| 3.15.3 | OB | labels | 1.13002 | 18.93269 | 16.12742 | 0.070 | 1.174 | 0.060 | ≥49 | all | ≥74 | H |
| 3.15.3 | OB | shipping | 0.52935 | 41.85146 | 35.80667 | 0.015 | 1.169 | 0.013 | never | all | never | H |
| 3.15.3 | OB | restock | 0.96802 | 61.89904 | 57.07256 | 0.017 | 1.085 | 0.016 | never | all | never | H |
| 3.15.3 | OB | events | 0.40108 | 55.03050 | 36.46392 | 0.011 | 1.509 | 0.007 | never | all | never | H |
| 3.15.3 | OB | dashboard | 0.46065 | 19.49160 | 16.62690 | 0.028 | 1.172 | 0.024 | never | all | never | H |
| 3.15.3 | BO | labels | 1.11662 | 16.70802 | 16.10394 | 0.069 | 1.038 | 0.067 | ≥49 | all | ≥65 | H |
| 3.15.3 | BO | shipping | 0.53017 | 39.50623 | 35.68514 | 0.015 | 1.107 | 0.013 | never | all | never | H |
| 3.15.3 | BO | restock | 0.99723 | 60.96760 | 57.13675 | 0.017 | 1.067 | 0.016 | never | all | never | H |
| 3.15.3 | BO | events | 0.41471 | 54.61921 | 36.42802 | 0.011 | 1.499 | 0.008 | never | all | never | H |
| 3.15.3 | BO | dashboard | 0.46098 | 18.63481 | 16.65725 | 0.028 | 1.119 | 0.025 | never | all | never | H |

### Setup and learned routes

Group columns give decisions. Reference means direct callbacks in O and the handwritten job in B.

| Python | Pair | Task | Plan | Bind ms | Generate ms | Tune ms | Total ms | Group 1 | Group 0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | labels | O | 0.72962 | 0.97533 | 15.57312 | 17.27808 | configured | reference |
| 3.13.18 | OB | labels | B | 0.00937 | 1.01079 | 14.01392 | 15.03408 | configured | reference |
| 3.13.18 | OB | shipping | O | 1.97863 | 0.35825 | 39.99538 | 42.33225 | integers | reference |
| 3.13.18 | OB | shipping | B | 0.01188 | 0.35892 | 35.70788 | 36.07867 | reference | reference |
| 3.13.18 | OB | restock | O | 0.01287 | 0.45521 | 66.22137 | 66.68946 | reference | reference |
| 3.13.18 | OB | restock | B | 0.01267 | 0.46554 | 61.23146 | 61.70967 | reference | reference |
| 3.13.18 | OB | events | O | 0.00758 | 0.82792 | 57.74958 | 58.58508 | table | table |
| 3.13.18 | OB | events | B | 0.00617 | 0.81425 | 39.17587 | 39.99629 | reference | reference |
| 3.13.18 | OB | dashboard | O | 0.51800 | 0.23000 | 19.52212 | 20.27013 | table | table |
| 3.13.18 | OB | dashboard | B | 0.01267 | 0.23017 | 17.29817 | 17.54100 | reference | reference |
| 3.13.18 | BO | labels | B | 0.01200 | 0.95554 | 13.62538 | 14.59292 | configured | reference |
| 3.13.18 | BO | labels | O | 0.00592 | 0.97442 | 14.54675 | 15.52708 | configured | reference |
| 3.13.18 | BO | shipping | B | 0.01004 | 0.35363 | 35.72596 | 36.08962 | reference | reference |
| 3.13.18 | BO | shipping | O | 0.00933 | 0.35983 | 39.68546 | 40.05463 | integers | reference |
| 3.13.18 | BO | restock | B | 0.01537 | 0.45408 | 61.25808 | 61.72754 | reference | reference |
| 3.13.18 | BO | restock | O | 0.01121 | 0.47821 | 64.37967 | 64.86908 | reference | reference |
| 3.13.18 | BO | events | B | 0.00575 | 0.79287 | 39.02262 | 39.82125 | reference | reference |
| 3.13.18 | BO | events | O | 0.00550 | 0.79663 | 57.65108 | 58.45321 | table | table |
| 3.13.18 | BO | dashboard | B | 0.01117 | 0.23225 | 17.25454 | 17.49796 | reference | reference |
| 3.13.18 | BO | dashboard | O | 0.01104 | 0.23000 | 19.33725 | 19.57829 | table | table |
| 3.15.3 | OB | labels | O | 0.78275 | 1.02412 | 16.24267 | 18.04954 | configured | reference |
| 3.15.3 | OB | labels | B | 0.00996 | 1.07546 | 14.23054 | 15.31596 | configured | reference |
| 3.15.3 | OB | shipping | O | 2.02092 | 0.35387 | 38.63471 | 41.00950 | integers | reference |
| 3.15.3 | OB | shipping | B | 0.01158 | 0.33946 | 34.92121 | 35.27225 | reference | reference |
| 3.15.3 | OB | restock | O | 0.01175 | 0.28446 | 60.11858 | 60.41479 | reference | reference |
| 3.15.3 | OB | restock | B | 0.01171 | 0.30412 | 55.78388 | 56.09971 | reference | reference |
| 3.15.3 | OB | events | O | 0.01362 | 0.73021 | 53.76100 | 54.50483 | table | table |
| 3.15.3 | OB | events | B | 0.00896 | 0.70596 | 35.34408 | 36.05900 | reference | reference |
| 3.15.3 | OB | dashboard | O | 0.77421 | 0.21150 | 17.80417 | 18.78987 | table | table |
| 3.15.3 | OB | dashboard | B | 0.01321 | 0.21033 | 15.93817 | 16.16171 | reference | reference |
| 3.15.3 | BO | labels | B | 0.01008 | 1.02542 | 14.26817 | 15.30367 | configured | reference |
| 3.15.3 | BO | labels | O | 0.00579 | 1.03146 | 14.79825 | 15.83550 | configured | reference |
| 3.15.3 | BO | shipping | B | 0.00958 | 0.32779 | 34.81317 | 35.15054 | reference | reference |
| 3.15.3 | BO | shipping | O | 0.00912 | 0.33021 | 38.32450 | 38.66383 | integers | reference |
| 3.15.3 | BO | restock | B | 0.01579 | 0.28487 | 55.83629 | 56.13696 | reference | reference |
| 3.15.3 | BO | restock | O | 0.01067 | 0.28613 | 59.15237 | 59.44917 | reference | reference |
| 3.15.3 | BO | events | B | 0.00937 | 0.69063 | 35.31075 | 36.01075 | reference | reference |
| 3.15.3 | BO | events | O | 0.00796 | 0.70425 | 53.22504 | 53.93725 | table | table |
| 3.15.3 | BO | dashboard | B | 0.01108 | 0.20388 | 15.97742 | 16.19237 | reference | reference |
| 3.15.3 | BO | dashboard | O | 0.01083 | 0.20617 | 17.71433 | 17.93133 | table | table |

### All held jobs after setup

G gives the group. The final column lists every method strictly faster than B, before rounding.

| Python | Pair | Task | Seed | Load | G | O route | B route | H ms | O ms | B ms | H/B | O/B | H/O | Faster than B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | labels | 8434799 | local | 1 | configured | configured | 0.26285 | 0.12412 | 0.12473 | 2.107 | 0.995 | 2.118 | O |
| 3.13.18 | OB | labels | 8434799 | churn | 0 | reference | reference | 0.27635 | 0.30819 | 0.27273 | 1.013 | 1.130 | 0.897 | — |
| 3.13.18 | OB | labels | 23067197 | local | 1 | configured | configured | 0.27331 | 0.12592 | 0.12621 | 2.166 | 0.998 | 2.171 | O |
| 3.13.18 | OB | labels | 23067197 | churn | 0 | reference | reference | 0.25975 | 0.29256 | 0.26273 | 0.989 | 1.114 | 0.888 | H |
| 3.13.18 | OB | shipping | 8434799 | local | 1 | integers | reference | 0.14879 | 0.16154 | 0.14960 | 0.995 | 1.080 | 0.921 | H |
| 3.13.18 | OB | shipping | 8434799 | churn | 0 | reference | reference | 0.14867 | 0.30400 | 0.14883 | 0.999 | 2.043 | 0.489 | H |
| 3.13.18 | OB | shipping | 23067197 | local | 1 | integers | reference | 0.14467 | 0.16248 | 0.14617 | 0.990 | 1.112 | 0.890 | H |
| 3.13.18 | OB | shipping | 23067197 | churn | 0 | reference | reference | 0.14696 | 0.30125 | 0.14660 | 1.002 | 2.055 | 0.488 | — |
| 3.13.18 | OB | restock | 8434799 | local | 1 | reference | reference | 0.24952 | 0.40723 | 0.25023 | 0.997 | 1.627 | 0.613 | H |
| 3.13.18 | OB | restock | 8434799 | churn | 0 | reference | reference | 0.26325 | 0.44927 | 0.26479 | 0.994 | 1.697 | 0.586 | H |
| 3.13.18 | OB | restock | 23067197 | local | 1 | reference | reference | 0.25535 | 0.41333 | 0.25523 | 1.000 | 1.619 | 0.618 | — |
| 3.13.18 | OB | restock | 23067197 | churn | 0 | reference | reference | 0.26573 | 0.44988 | 0.26544 | 1.001 | 1.695 | 0.591 | — |
| 3.13.18 | OB | events | 8434799 | local | 0 | table | reference | 0.09071 | 0.18363 | 0.09194 | 0.987 | 1.997 | 0.494 | H |
| 3.13.18 | OB | events | 8434799 | churn | 0 | table | reference | 0.09069 | 0.18321 | 0.09177 | 0.988 | 1.996 | 0.495 | H |
| 3.13.18 | OB | events | 23067197 | local | 1 | table | reference | 0.09115 | 0.18467 | 0.09167 | 0.994 | 2.015 | 0.494 | H |
| 3.13.18 | OB | events | 23067197 | churn | 0 | table | reference | 0.09096 | 0.18669 | 0.09179 | 0.991 | 2.034 | 0.487 | H |
| 3.13.18 | OB | dashboard | 8434799 | local | 1 | table | reference | 0.11275 | 0.19517 | 0.11404 | 0.989 | 1.711 | 0.578 | H |
| 3.13.18 | OB | dashboard | 8434799 | churn | 0 | table | reference | 0.11354 | 0.20592 | 0.11438 | 0.993 | 1.800 | 0.551 | H |
| 3.13.18 | OB | dashboard | 23067197 | local | 1 | table | reference | 0.11177 | 0.19398 | 0.11244 | 0.994 | 1.725 | 0.576 | H |
| 3.13.18 | OB | dashboard | 23067197 | churn | 0 | table | reference | 0.11419 | 0.20273 | 0.11500 | 0.993 | 1.763 | 0.563 | H |
| 3.13.18 | BO | labels | 8434799 | local | 1 | configured | configured | 0.26000 | 0.12144 | 0.12046 | 2.158 | 1.008 | 2.141 | — |
| 3.13.18 | BO | labels | 8434799 | churn | 0 | reference | reference | 0.26483 | 0.29665 | 0.26431 | 1.002 | 1.122 | 0.893 | — |
| 3.13.18 | BO | labels | 23067197 | local | 1 | configured | configured | 0.28513 | 0.12919 | 0.12940 | 2.204 | 0.998 | 2.207 | O |
| 3.13.18 | BO | labels | 23067197 | churn | 0 | reference | reference | 0.27090 | 0.30106 | 0.27100 | 1.000 | 1.111 | 0.900 | H |
| 3.13.18 | BO | shipping | 8434799 | local | 1 | integers | reference | 0.14827 | 0.16221 | 0.14983 | 0.990 | 1.083 | 0.914 | H |
| 3.13.18 | BO | shipping | 8434799 | churn | 0 | reference | reference | 0.14623 | 0.30169 | 0.14748 | 0.992 | 2.046 | 0.485 | H |
| 3.13.18 | BO | shipping | 23067197 | local | 1 | integers | reference | 0.14335 | 0.16246 | 0.14490 | 0.989 | 1.121 | 0.882 | H |
| 3.13.18 | BO | shipping | 23067197 | churn | 0 | reference | reference | 0.14613 | 0.30058 | 0.14744 | 0.991 | 2.039 | 0.486 | H |
| 3.13.18 | BO | restock | 8434799 | local | 1 | reference | reference | 0.24792 | 0.40892 | 0.24867 | 0.997 | 1.644 | 0.606 | H |
| 3.13.18 | BO | restock | 8434799 | churn | 0 | reference | reference | 0.26527 | 0.44927 | 0.26677 | 0.994 | 1.684 | 0.590 | H |
| 3.13.18 | BO | restock | 23067197 | local | 1 | reference | reference | 0.25421 | 0.41167 | 0.25635 | 0.992 | 1.606 | 0.618 | H |
| 3.13.18 | BO | restock | 23067197 | churn | 0 | reference | reference | 0.26546 | 0.44819 | 0.26619 | 0.997 | 1.684 | 0.592 | H |
| 3.13.18 | BO | events | 8434799 | local | 0 | table | reference | 0.09108 | 0.18802 | 0.09208 | 0.989 | 2.042 | 0.484 | H |
| 3.13.18 | BO | events | 8434799 | churn | 0 | table | reference | 0.09073 | 0.18385 | 0.09219 | 0.984 | 1.994 | 0.493 | H |
| 3.13.18 | BO | events | 23067197 | local | 1 | table | reference | 0.09085 | 0.18450 | 0.09179 | 0.990 | 2.010 | 0.492 | H |
| 3.13.18 | BO | events | 23067197 | churn | 0 | table | reference | 0.09071 | 0.18417 | 0.09169 | 0.989 | 2.009 | 0.493 | H |
| 3.13.18 | BO | dashboard | 8434799 | local | 1 | table | reference | 0.11269 | 0.19531 | 0.11365 | 0.992 | 1.719 | 0.577 | H |
| 3.13.18 | BO | dashboard | 8434799 | churn | 0 | table | reference | 0.11350 | 0.20317 | 0.11435 | 0.993 | 1.777 | 0.559 | H |
| 3.13.18 | BO | dashboard | 23067197 | local | 1 | table | reference | 0.11188 | 0.19319 | 0.11281 | 0.992 | 1.712 | 0.579 | H |
| 3.13.18 | BO | dashboard | 23067197 | churn | 0 | table | reference | 0.11402 | 0.20292 | 0.11504 | 0.991 | 1.764 | 0.562 | H |
| 3.15.3 | OB | labels | 8434799 | local | 1 | configured | configured | 0.27498 | 0.12246 | 0.12317 | 2.233 | 0.994 | 2.245 | O |
| 3.15.3 | OB | labels | 8434799 | churn | 0 | reference | reference | 0.27552 | 0.31735 | 0.27958 | 0.985 | 1.135 | 0.868 | H |
| 3.15.3 | OB | labels | 23067197 | local | 1 | configured | configured | 0.29677 | 0.12554 | 0.12548 | 2.365 | 1.000 | 2.364 | — |
| 3.15.3 | OB | labels | 23067197 | churn | 0 | reference | reference | 0.28275 | 0.31779 | 0.28323 | 0.998 | 1.122 | 0.890 | H |
| 3.15.3 | OB | shipping | 8434799 | local | 1 | integers | reference | 0.13035 | 0.15360 | 0.13204 | 0.987 | 1.163 | 0.849 | H |
| 3.15.3 | OB | shipping | 8434799 | churn | 0 | reference | reference | 0.13371 | 0.26829 | 0.13490 | 0.991 | 1.989 | 0.498 | H |
| 3.15.3 | OB | shipping | 23067197 | local | 1 | integers | reference | 0.13069 | 0.15227 | 0.13192 | 0.991 | 1.154 | 0.858 | H |
| 3.15.3 | OB | shipping | 23067197 | churn | 0 | reference | reference | 0.13460 | 0.26779 | 0.13556 | 0.993 | 1.975 | 0.503 | H |
| 3.15.3 | OB | restock | 8434799 | local | 1 | reference | reference | 0.23810 | 0.35846 | 0.23940 | 0.995 | 1.497 | 0.664 | H |
| 3.15.3 | OB | restock | 8434799 | churn | 0 | reference | reference | 0.24392 | 0.38865 | 0.24763 | 0.985 | 1.569 | 0.628 | H |
| 3.15.3 | OB | restock | 23067197 | local | 1 | reference | reference | 0.24588 | 0.36156 | 0.24623 | 0.999 | 1.468 | 0.680 | H |
| 3.15.3 | OB | restock | 23067197 | churn | 0 | reference | reference | 0.24013 | 0.37558 | 0.23960 | 1.002 | 1.568 | 0.639 | — |
| 3.15.3 | OB | events | 8434799 | local | 0 | table | reference | 0.10063 | 0.13181 | 0.10169 | 0.990 | 1.296 | 0.763 | H |
| 3.15.3 | OB | events | 8434799 | churn | 0 | table | reference | 0.09985 | 0.13123 | 0.10085 | 0.990 | 1.301 | 0.761 | H |
| 3.15.3 | OB | events | 23067197 | local | 1 | table | reference | 0.10004 | 0.13173 | 0.10081 | 0.992 | 1.307 | 0.759 | H |
| 3.15.3 | OB | events | 23067197 | churn | 0 | table | reference | 0.10056 | 0.13090 | 0.10156 | 0.990 | 1.289 | 0.768 | H |
| 3.15.3 | OB | dashboard | 8434799 | local | 1 | table | reference | 0.11517 | 0.17152 | 0.11638 | 0.990 | 1.474 | 0.671 | H |
| 3.15.3 | OB | dashboard | 8434799 | churn | 0 | table | reference | 0.11554 | 0.18052 | 0.11688 | 0.989 | 1.545 | 0.640 | H |
| 3.15.3 | OB | dashboard | 23067197 | local | 1 | table | reference | 0.11346 | 0.16940 | 0.11483 | 0.988 | 1.475 | 0.670 | H |
| 3.15.3 | OB | dashboard | 23067197 | churn | 0 | table | reference | 0.11648 | 0.18029 | 0.11710 | 0.995 | 1.540 | 0.646 | H |
| 3.15.3 | BO | labels | 8434799 | local | 1 | configured | configured | 0.26975 | 0.12171 | 0.12185 | 2.214 | 0.999 | 2.216 | O |
| 3.15.3 | BO | labels | 8434799 | churn | 0 | reference | reference | 0.27408 | 0.31071 | 0.27371 | 1.001 | 1.135 | 0.882 | — |
| 3.15.3 | BO | labels | 23067197 | local | 1 | configured | configured | 0.29369 | 0.12515 | 0.12531 | 2.344 | 0.999 | 2.347 | O |
| 3.15.3 | BO | labels | 23067197 | churn | 0 | reference | reference | 0.27910 | 0.31496 | 0.27940 | 0.999 | 1.127 | 0.886 | H |
| 3.15.3 | BO | shipping | 8434799 | local | 1 | integers | reference | 0.13096 | 0.15577 | 0.13204 | 0.992 | 1.180 | 0.841 | H |
| 3.15.3 | BO | shipping | 8434799 | churn | 0 | reference | reference | 0.13373 | 0.26704 | 0.13481 | 0.992 | 1.981 | 0.501 | H |
| 3.15.3 | BO | shipping | 23067197 | local | 1 | integers | reference | 0.13075 | 0.15217 | 0.13198 | 0.991 | 1.153 | 0.859 | H |
| 3.15.3 | BO | shipping | 23067197 | churn | 0 | reference | reference | 0.13473 | 0.26742 | 0.13577 | 0.992 | 1.970 | 0.504 | H |
| 3.15.3 | BO | restock | 8434799 | local | 1 | reference | reference | 0.24519 | 0.36594 | 0.24594 | 0.997 | 1.488 | 0.670 | H |
| 3.15.3 | BO | restock | 8434799 | churn | 0 | reference | reference | 0.25090 | 0.39219 | 0.25081 | 1.000 | 1.564 | 0.640 | — |
| 3.15.3 | BO | restock | 23067197 | local | 1 | reference | reference | 0.25146 | 0.36875 | 0.25210 | 0.997 | 1.463 | 0.682 | H |
| 3.15.3 | BO | restock | 23067197 | churn | 0 | reference | reference | 0.24969 | 0.39156 | 0.25094 | 0.995 | 1.560 | 0.638 | H |
| 3.15.3 | BO | events | 8434799 | local | 0 | table | reference | 0.10008 | 0.13248 | 0.10131 | 0.988 | 1.308 | 0.755 | H |
| 3.15.3 | BO | events | 8434799 | churn | 0 | table | reference | 0.09967 | 0.13104 | 0.10102 | 0.987 | 1.297 | 0.761 | H |
| 3.15.3 | BO | events | 23067197 | local | 1 | table | reference | 0.10083 | 0.13179 | 0.10175 | 0.991 | 1.295 | 0.765 | H |
| 3.15.3 | BO | events | 23067197 | churn | 0 | table | reference | 0.11413 | 0.28665 | 0.11319 | 1.008 | 2.532 | 0.398 | — |
| 3.15.3 | BO | dashboard | 8434799 | local | 1 | table | reference | 0.11444 | 0.17319 | 0.11600 | 0.987 | 1.493 | 0.661 | H |
| 3.15.3 | BO | dashboard | 8434799 | churn | 0 | table | reference | 0.11627 | 0.17938 | 0.11694 | 0.994 | 1.534 | 0.648 | H |
| 3.15.3 | BO | dashboard | 23067197 | local | 1 | table | reference | 0.11383 | 0.16946 | 0.11488 | 0.991 | 1.475 | 0.672 | H |
| 3.15.3 | BO | dashboard | 23067197 | churn | 0 | table | reference | 0.11644 | 0.18146 | 0.11706 | 0.995 | 1.550 | 0.642 | H |

## Native integer program enabled

Compilation and loading are separate. Only integer-eligible applications repeat here.

| Python | Compile ms | Load ms | Bytes |
| --- | --- | --- | --- |
| 3.13.18 | 226.63975 | 26.22646 | 54688 |
| 3.15.3 | 225.38983 | 29.14192 | 54688 |

### Pair totals

First counts four-job application cycles with setup. Steady counts individual jobs after setup. Local and churn split those same jobs. Each comparison gives the ratio of sums, geometric mean and unrounded wins/ties/losses for the denominator.

| Python | Pair | Scope | N | H/B | GM | W/T/L | O/B | GM | W/T/L | H/O | GM | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | first | 3 | 0.022 | 0.023 | 0/0/3 | 1.125 | 1.142 | 3/0/0 | 0.020 | 0.021 | 0/0/3 |
| 3.13.18 | OB | steady | 12 | 1.162 | 1.264 | 6/0/6 | 1.389 | 1.271 | 10/0/2 | 0.837 | 0.994 | 4/0/8 |
| 3.13.18 | OB | local | 6 | 1.382 | 1.589 | 4/0/2 | 1.012 | 1.014 | 4/0/2 | 1.365 | 1.566 | 4/0/2 |
| 3.13.18 | OB | churn | 6 | 1.011 | 1.005 | 2/0/4 | 1.650 | 1.594 | 6/0/0 | 0.612 | 0.631 | 0/0/6 |
| 3.13.18 | BO | first | 3 | 0.022 | 0.023 | 0/0/3 | 1.107 | 1.122 | 3/0/0 | 0.020 | 0.021 | 0/0/3 |
| 3.13.18 | BO | steady | 12 | 1.155 | 1.257 | 4/0/8 | 1.393 | 1.274 | 11/0/1 | 0.829 | 0.987 | 4/0/8 |
| 3.13.18 | BO | local | 6 | 1.387 | 1.594 | 4/0/2 | 1.012 | 1.015 | 5/0/1 | 1.370 | 1.571 | 4/0/2 |
| 3.13.18 | BO | churn | 6 | 0.991 | 0.992 | 0/0/6 | 1.661 | 1.599 | 6/0/0 | 0.597 | 0.620 | 0/0/6 |
| 3.15.3 | OB | first | 3 | 0.022 | 0.023 | 0/0/3 | 1.113 | 1.128 | 3/0/0 | 0.020 | 0.021 | 0/0/3 |
| 3.15.3 | OB | steady | 12 | 1.213 | 1.306 | 7/0/5 | 1.321 | 1.206 | 10/0/2 | 0.918 | 1.083 | 6/0/6 |
| 3.15.3 | OB | local | 6 | 1.554 | 1.714 | 6/0/0 | 1.004 | 1.001 | 4/0/2 | 1.548 | 1.713 | 6/0/0 |
| 3.15.3 | OB | churn | 6 | 0.997 | 0.995 | 1/0/5 | 1.522 | 1.455 | 6/0/0 | 0.655 | 0.684 | 0/0/6 |
| 3.15.3 | BO | first | 3 | 0.022 | 0.023 | 0/0/3 | 1.090 | 1.103 | 3/0/0 | 0.020 | 0.021 | 0/0/3 |
| 3.15.3 | BO | steady | 12 | 1.214 | 1.308 | 6/0/6 | 1.321 | 1.208 | 10/0/2 | 0.918 | 1.083 | 6/0/6 |
| 3.15.3 | BO | local | 6 | 1.559 | 1.721 | 6/0/0 | 1.007 | 1.005 | 4/0/2 | 1.549 | 1.712 | 6/0/0 |
| 3.15.3 | BO | churn | 6 | 0.995 | 0.994 | 0/0/6 | 1.521 | 1.452 | 6/0/0 | 0.654 | 0.685 | 0/0/6 |

### Four jobs including setup

The inequality columns show all projected positive cycle counts at which the named plan costs at most its comparator. This assumes the same job mix and medians indefinitely. An initial saving can expire.

| Python | Pair | Task | H ms | O ms | B ms | H/B | O/B | H/O | B ≤ H | B ≤ O | O ≤ H | Faster than B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | shipping | 0.59598 | 32.45385 | 26.67521 | 0.022 | 1.217 | 0.018 | ≥125 | all | never | H |
| 3.13.18 | OB | restock | 1.07108 | 56.10885 | 52.24000 | 0.021 | 1.074 | 0.019 | ≥582 | all | never | H |
| 3.13.18 | OB | dashboard | 0.45321 | 18.37904 | 16.10985 | 0.028 | 1.141 | 0.025 | never | all | never | H |
| 3.13.18 | BO | shipping | 0.59423 | 31.79625 | 27.23217 | 0.022 | 1.168 | 0.019 | ≥129 | all | never | H |
| 3.13.18 | BO | restock | 1.04519 | 55.99250 | 52.43500 | 0.020 | 1.068 | 0.019 | ≥705 | all | never | H |
| 3.13.18 | BO | dashboard | 0.45000 | 18.21427 | 16.07563 | 0.028 | 1.133 | 0.025 | never | all | never | H |
| 3.15.3 | OB | shipping | 0.53117 | 31.81648 | 26.39810 | 0.020 | 1.205 | 0.017 | ≥150 | all | never | H |
| 3.15.3 | OB | restock | 0.97500 | 50.69173 | 47.81119 | 0.020 | 1.060 | 0.019 | ≥347 | all | never | H |
| 3.15.3 | OB | dashboard | 0.45921 | 16.53698 | 14.74281 | 0.031 | 1.122 | 0.028 | ≥411 | all | ≥595 | H |
| 3.15.3 | BO | shipping | 0.53181 | 30.07992 | 26.38771 | 0.020 | 1.140 | 0.018 | ≥149 | all | never | H |
| 3.15.3 | BO | restock | 0.97437 | 50.43789 | 47.86344 | 0.020 | 1.054 | 0.019 | ≥352 | all | never | H |
| 3.15.3 | BO | dashboard | 0.45975 | 16.42648 | 14.69425 | 0.031 | 1.118 | 0.028 | ≥385 | all | ≥562 | H |

### Setup and learned routes

Group columns give decisions. Reference means direct callbacks in O and the handwritten job in B.

| Python | Pair | Task | Plan | Bind ms | Generate ms | Tune ms | Total ms | Group 1 | Group 0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | shipping | O | 0.02579 | 0.44638 | 31.28742 | 31.75958 | integers | reference |
| 3.13.18 | OB | shipping | B | 0.01196 | 0.36333 | 25.91521 | 26.29050 | integers | reference |
| 3.13.18 | OB | restock | O | 0.01292 | 0.46733 | 54.30725 | 54.78750 | integers | integers |
| 3.13.18 | OB | restock | B | 0.01154 | 0.46300 | 50.78254 | 51.25708 | integers | reference |
| 3.13.18 | OB | dashboard | O | 0.01992 | 0.24300 | 17.59792 | 17.86083 | integers | integers |
| 3.13.18 | OB | dashboard | B | 0.01196 | 0.23596 | 15.40550 | 15.65342 | reference | reference |
| 3.13.18 | BO | shipping | B | 0.01100 | 0.34608 | 26.49054 | 26.84762 | integers | reference |
| 3.13.18 | BO | shipping | O | 0.01017 | 0.35858 | 30.73763 | 31.10638 | integers | reference |
| 3.13.18 | BO | restock | B | 0.01238 | 0.45208 | 50.99842 | 51.46287 | integers | reference |
| 3.13.18 | BO | restock | O | 0.01100 | 0.46633 | 54.19779 | 54.67512 | integers | integers |
| 3.13.18 | BO | dashboard | B | 0.01242 | 0.22867 | 15.38171 | 15.62279 | reference | reference |
| 3.13.18 | BO | dashboard | O | 0.01096 | 0.22567 | 17.46379 | 17.70042 | integers | integers |
| 3.15.3 | OB | shipping | O | 0.02650 | 0.42388 | 30.74879 | 31.19917 | integers | reference |
| 3.15.3 | OB | shipping | B | 0.01079 | 0.33825 | 25.69200 | 26.04104 | integers | reference |
| 3.15.3 | OB | restock | O | 0.01058 | 0.28308 | 49.30583 | 49.59950 | integers | integers |
| 3.15.3 | OB | restock | B | 0.01000 | 0.30267 | 46.65925 | 46.97192 | integers | reference |
| 3.15.3 | OB | dashboard | O | 0.02100 | 0.21233 | 15.87154 | 16.10487 | integers | integers |
| 3.15.3 | OB | dashboard | B | 0.01125 | 0.22175 | 14.08546 | 14.31846 | integers | reference |
| 3.15.3 | BO | shipping | B | 0.00962 | 0.32546 | 25.69596 | 26.03104 | integers | reference |
| 3.15.3 | BO | shipping | O | 0.00867 | 0.32825 | 29.12600 | 29.46292 | integers | reference |
| 3.15.3 | BO | restock | B | 0.01042 | 0.28050 | 46.73192 | 47.02283 | integers | reference |
| 3.15.3 | BO | restock | O | 0.00979 | 0.29375 | 49.04204 | 49.34558 | integers | integers |
| 3.15.3 | BO | dashboard | B | 0.01121 | 0.21354 | 14.04683 | 14.27158 | integers | reference |
| 3.15.3 | BO | dashboard | O | 0.01046 | 0.20533 | 15.77942 | 15.99521 | integers | integers |

### All held jobs after setup

G gives the group. The final column lists every method strictly faster than B, before rounding.

| Python | Pair | Task | Seed | Load | G | O route | B route | H ms | O ms | B ms | H/B | O/B | H/O | Faster than B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | shipping | 8434799 | local | 1 | integers | integers | 0.15271 | 0.04394 | 0.04406 | 3.466 | 0.997 | 3.476 | O |
| 3.13.18 | OB | shipping | 8434799 | churn | 0 | reference | reference | 0.14769 | 0.30190 | 0.14933 | 0.989 | 2.022 | 0.489 | H |
| 3.13.18 | OB | shipping | 23067197 | local | 1 | integers | integers | 0.14513 | 0.04296 | 0.04248 | 3.416 | 1.011 | 3.378 | — |
| 3.13.18 | OB | shipping | 23067197 | churn | 0 | reference | reference | 0.15046 | 0.30548 | 0.14883 | 1.011 | 2.052 | 0.493 | — |
| 3.13.18 | OB | restock | 8434799 | local | 1 | integers | integers | 0.25090 | 0.21250 | 0.21294 | 1.178 | 0.998 | 1.181 | O |
| 3.13.18 | OB | restock | 8434799 | churn | 0 | integers | reference | 0.26740 | 0.43417 | 0.26894 | 0.994 | 1.614 | 0.616 | H |
| 3.13.18 | OB | restock | 23067197 | local | 1 | integers | integers | 0.25762 | 0.22083 | 0.22044 | 1.169 | 1.002 | 1.167 | — |
| 3.13.18 | OB | restock | 23067197 | churn | 0 | integers | reference | 0.29517 | 0.45385 | 0.28060 | 1.052 | 1.617 | 0.650 | — |
| 3.13.18 | OB | dashboard | 8434799 | local | 1 | integers | reference | 0.11335 | 0.12092 | 0.11402 | 0.994 | 1.060 | 0.937 | H |
| 3.13.18 | OB | dashboard | 8434799 | churn | 0 | integers | reference | 0.11396 | 0.14031 | 0.11446 | 0.996 | 1.226 | 0.812 | H |
| 3.13.18 | OB | dashboard | 23067197 | local | 1 | integers | reference | 0.11179 | 0.11473 | 0.11271 | 0.992 | 1.018 | 0.974 | H |
| 3.13.18 | OB | dashboard | 23067197 | churn | 0 | integers | reference | 0.11410 | 0.14225 | 0.11525 | 0.990 | 1.234 | 0.802 | H |
| 3.13.18 | BO | shipping | 8434799 | local | 1 | integers | integers | 0.15188 | 0.04404 | 0.04377 | 3.470 | 1.006 | 3.448 | — |
| 3.13.18 | BO | shipping | 8434799 | churn | 0 | reference | reference | 0.14825 | 0.30256 | 0.14881 | 0.996 | 2.033 | 0.490 | H |
| 3.13.18 | BO | shipping | 23067197 | local | 1 | integers | integers | 0.14629 | 0.04283 | 0.04265 | 3.430 | 1.004 | 3.415 | — |
| 3.13.18 | BO | shipping | 23067197 | churn | 0 | reference | reference | 0.14781 | 0.30044 | 0.14931 | 0.990 | 2.012 | 0.492 | H |
| 3.13.18 | BO | restock | 8434799 | local | 1 | integers | integers | 0.25706 | 0.21567 | 0.21531 | 1.194 | 1.002 | 1.192 | — |
| 3.13.18 | BO | restock | 8434799 | churn | 0 | integers | reference | 0.26548 | 0.44006 | 0.26727 | 0.993 | 1.646 | 0.603 | H |
| 3.13.18 | BO | restock | 23067197 | local | 1 | integers | integers | 0.25771 | 0.22017 | 0.22069 | 1.168 | 0.998 | 1.171 | O |
| 3.13.18 | BO | restock | 23067197 | churn | 0 | integers | reference | 0.26494 | 0.44148 | 0.26885 | 0.985 | 1.642 | 0.600 | H |
| 3.13.18 | BO | dashboard | 8434799 | local | 1 | integers | reference | 0.11219 | 0.11815 | 0.11283 | 0.994 | 1.047 | 0.950 | H |
| 3.13.18 | BO | dashboard | 8434799 | churn | 0 | integers | reference | 0.11298 | 0.13979 | 0.11396 | 0.991 | 1.227 | 0.808 | H |
| 3.13.18 | BO | dashboard | 23067197 | local | 1 | integers | reference | 0.11148 | 0.11579 | 0.11210 | 0.994 | 1.033 | 0.963 | H |
| 3.13.18 | BO | dashboard | 23067197 | churn | 0 | integers | reference | 0.11335 | 0.14012 | 0.11394 | 0.995 | 1.230 | 0.809 | H |
| 3.15.3 | OB | shipping | 8434799 | local | 1 | integers | integers | 0.13069 | 0.04317 | 0.04333 | 3.016 | 0.996 | 3.028 | O |
| 3.15.3 | OB | shipping | 8434799 | churn | 0 | reference | reference | 0.13415 | 0.26621 | 0.13531 | 0.991 | 1.967 | 0.504 | H |
| 3.15.3 | OB | shipping | 23067197 | local | 1 | integers | integers | 0.13108 | 0.04267 | 0.04267 | 3.072 | 1.000 | 3.072 | — |
| 3.15.3 | OB | shipping | 23067197 | churn | 0 | reference | reference | 0.13525 | 0.26527 | 0.13575 | 0.996 | 1.954 | 0.510 | H |
| 3.15.3 | OB | restock | 8434799 | local | 1 | integers | integers | 0.23915 | 0.17558 | 0.17196 | 1.391 | 1.021 | 1.362 | — |
| 3.15.3 | OB | restock | 8434799 | churn | 0 | integers | reference | 0.24633 | 0.36679 | 0.24458 | 1.007 | 1.500 | 0.672 | — |
| 3.15.3 | OB | restock | 23067197 | local | 1 | integers | integers | 0.24652 | 0.17952 | 0.17910 | 1.376 | 1.002 | 1.373 | — |
| 3.15.3 | OB | restock | 23067197 | churn | 0 | integers | reference | 0.24300 | 0.37033 | 0.24363 | 0.997 | 1.520 | 0.656 | H |
| 3.15.3 | OB | dashboard | 8434799 | local | 1 | integers | integers | 0.11500 | 0.09656 | 0.09650 | 1.192 | 1.001 | 1.191 | — |
| 3.15.3 | OB | dashboard | 8434799 | churn | 0 | integers | reference | 0.11500 | 0.12165 | 0.11646 | 0.987 | 1.045 | 0.945 | H |
| 3.15.3 | OB | dashboard | 23067197 | local | 1 | integers | integers | 0.11365 | 0.09312 | 0.09465 | 1.201 | 0.984 | 1.220 | O |
| 3.15.3 | OB | dashboard | 23067197 | churn | 0 | integers | reference | 0.11556 | 0.12077 | 0.11675 | 0.990 | 1.034 | 0.957 | H |
| 3.15.3 | BO | shipping | 8434799 | local | 1 | integers | integers | 0.13077 | 0.04375 | 0.04335 | 3.016 | 1.009 | 2.989 | — |
| 3.15.3 | BO | shipping | 8434799 | churn | 0 | reference | reference | 0.13462 | 0.26565 | 0.13500 | 0.997 | 1.968 | 0.507 | H |
| 3.15.3 | BO | shipping | 23067197 | local | 1 | integers | integers | 0.13129 | 0.04248 | 0.04256 | 3.085 | 0.998 | 3.091 | O |
| 3.15.3 | BO | shipping | 23067197 | churn | 0 | reference | reference | 0.13512 | 0.26513 | 0.13575 | 0.995 | 1.953 | 0.510 | H |
| 3.15.3 | BO | restock | 8434799 | local | 1 | integers | integers | 0.24088 | 0.17535 | 0.17163 | 1.403 | 1.022 | 1.374 | — |
| 3.15.3 | BO | restock | 8434799 | churn | 0 | integers | reference | 0.24458 | 0.37040 | 0.24544 | 0.997 | 1.509 | 0.660 | H |
| 3.15.3 | BO | restock | 23067197 | local | 1 | integers | integers | 0.24658 | 0.17958 | 0.18019 | 1.368 | 0.997 | 1.373 | O |
| 3.15.3 | BO | restock | 23067197 | churn | 0 | integers | reference | 0.24233 | 0.36698 | 0.24335 | 0.996 | 1.508 | 0.660 | H |
| 3.15.3 | BO | dashboard | 8434799 | local | 1 | integers | integers | 0.11490 | 0.09733 | 0.09679 | 1.187 | 1.006 | 1.180 | — |
| 3.15.3 | BO | dashboard | 8434799 | churn | 0 | integers | reference | 0.11473 | 0.12021 | 0.11577 | 0.991 | 1.038 | 0.954 | H |
| 3.15.3 | BO | dashboard | 23067197 | local | 1 | integers | integers | 0.11419 | 0.09319 | 0.09308 | 1.227 | 1.001 | 1.225 | — |
| 3.15.3 | BO | dashboard | 23067197 | churn | 0 | integers | reference | 0.11594 | 0.12054 | 0.11702 | 0.991 | 1.030 | 0.962 | H |

Small differences can reflect noise. [Plan](PLAN.md) · [Reproduction](README.md) · [Source lock](sources.json)
