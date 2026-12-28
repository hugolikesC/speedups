# Can the first complete job beat the original function?

H calls the handwritten function. F builds the stream and uses `first` once. T builds an independent stream, generates examples, tunes and runs one held job. **H/F above one means F beat direct Python.** T/F compares F with tuning. The benefit of avoiding training does not establish a saving against H.

Each job contains eight frames. Each median uses six independent program constructions or direct calls on identical inputs, one for every order. The process, imported modules and engine configuration are shared. Local and churn are generator labels. The native section repeats only the eligible tasks. Small differences may reflect noise.

[Registered plan](PLAN.md) · [Source lock](sources.json) · [Reproduction](README.md)

## Portable Python on 3.13.18

### Application and traffic totals

Times in ms sum individual job medians. The traffic rows split the same jobs. Both W/T/L columns count F wins, ties and losses versus the named method. A negative time saving means F took longer. The final three columns compare setup alone. F setup covers binding. T setup covers binding, generating samples and tuning. F still chooses a route inside the charged run.

| Group | Jobs | H | F | T | H/F | Saved vs H | W/T/L vs H | T/F | W/T/L vs T | F setup | T setup | Setup saved vs T |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| labels | 4 | 1.09898 | 0.79019 | 59.94269 | 1.3908 | 28.10% | 2/0/2 | 75.8588 | 4/0/0 | 0.02071 | 58.96808 | 99.96% |
| shipping | 4 | 0.58719 | 0.62602 | 145.60731 | 0.9380 | -6.61% | 0/0/4 | 232.5917 | 4/0/0 | 0.03494 | 145.00804 | 99.98% |
| restock | 4 | 1.03952 | 1.09871 | 255.66762 | 0.9461 | -5.69% | 0/0/4 | 232.6984 | 4/0/0 | 0.04548 | 254.59535 | 99.98% |
| events | 4 | 0.36456 | 0.38465 | 158.51983 | 0.9478 | -5.51% | 0/0/4 | 412.1198 | 4/0/0 | 0.01850 | 158.14817 | 99.99% |
| dashboard | 4 | 0.45150 | 0.49496 | 70.53302 | 0.9122 | -9.63% | 0/0/4 | 142.5030 | 4/0/0 | 0.04148 | 70.07223 | 99.94% |
| local | 10 | 1.76979 | 1.50921 | 346.44767 | 1.1727 | 14.72% | 2/0/8 | 229.5559 | 10/0/0 | 0.08262 | 344.76713 | 99.98% |
| churn | 10 | 1.77196 | 1.88531 | 343.82281 | 0.9399 | -6.40% | 0/0/10 | 182.3692 | 10/0/0 | 0.07848 | 342.02475 | 99.98% |
| All | 20 | 3.54175 | 3.39452 | 690.27048 | 1.0434 | 4.16% | 2/0/18 | 203.3485 | 20/0/0 | 0.16110 | 686.79188 | 99.98% |

### Every first job

The route for F comes from a separate check with a counted baseline. Reference means F dispatched to the existing function after binding. T choices count all six fresh selections. Times are in ms. W/T/L compares F against H within individual permutations. The last column lists methods with a strictly lower median than F before rounding.

| Application | Seed | Traffic | F route | T choices | H | F | T | H/F | T/F | W/T/L vs H | Faster than F |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| labels | 29501743 | local | map | configured ×6 | 0.27285 | 0.11456 | 15.25096 | 2.3817 | 133.1229 | 6/0/0 | — |
| labels | 29501743 | churn | reference | reference ×6 | 0.26502 | 0.28171 | 14.90685 | 0.9408 | 52.9160 | 0/0/6 | H |
| labels | 80731639 | local | map | reference ×6 | 0.29252 | 0.10690 | 14.89600 | 2.7365 | 139.3504 | 6/0/0 | — |
| labels | 80731639 | churn | reference | reference ×6 | 0.26858 | 0.28702 | 14.88888 | 0.9358 | 51.8739 | 0/0/6 | H |
| shipping | 29501743 | local | reference | reference ×6 | 0.14581 | 0.15610 | 36.45648 | 0.9341 | 233.5397 | 0/0/6 | H |
| shipping | 29501743 | churn | reference | reference ×6 | 0.14815 | 0.15775 | 36.29650 | 0.9391 | 230.0887 | 0/0/6 | H |
| shipping | 80731639 | local | reference | reference ×6 | 0.14383 | 0.15321 | 36.51062 | 0.9388 | 238.3068 | 0/0/6 | H |
| shipping | 80731639 | churn | reference | reference ×6 | 0.14940 | 0.15896 | 36.34371 | 0.9398 | 228.6365 | 0/0/6 | H |
| restock | 29501743 | local | reference | reference ×6 | 0.24900 | 0.26150 | 63.35681 | 0.9522 | 242.2823 | 1/0/5 | H |
| restock | 29501743 | churn | reference | reference ×6 | 0.26462 | 0.27904 | 63.50971 | 0.9483 | 227.5995 | 0/0/6 | H |
| restock | 80731639 | local | reference | reference ×6 | 0.26146 | 0.28127 | 65.42031 | 0.9296 | 232.5886 | 1/0/5 | H |
| restock | 80731639 | churn | reference | reference ×6 | 0.26444 | 0.27690 | 63.38079 | 0.9550 | 228.8975 | 1/0/5 | H |
| events | 29501743 | local | reference | reference ×6 | 0.09173 | 0.09677 | 39.66237 | 0.9479 | 409.8581 | 0/0/6 | H |
| events | 29501743 | churn | reference | reference ×6 | 0.09079 | 0.09621 | 39.68542 | 0.9437 | 412.4960 | 0/0/6 | H |
| events | 80731639 | local | reference | reference ×6 | 0.09102 | 0.09529 | 39.58515 | 0.9552 | 415.4133 | 0/0/6 | H |
| events | 80731639 | churn | reference | reference ×6 | 0.09102 | 0.09638 | 39.58690 | 0.9444 | 410.7590 | 0/0/6 | H |
| dashboard | 29501743 | local | reference | reference ×6 | 0.10587 | 0.11642 | 17.69110 | 0.9094 | 151.9639 | 0/0/6 | H |
| dashboard | 29501743 | churn | reference | reference ×6 | 0.11631 | 0.12719 | 17.61290 | 0.9145 | 138.4798 | 0/0/6 | H |
| dashboard | 80731639 | local | reference | reference ×6 | 0.11569 | 0.12719 | 17.61785 | 0.9096 | 138.5188 | 0/0/6 | H |
| dashboard | 80731639 | churn | reference | reference ×6 | 0.11363 | 0.12417 | 17.61117 | 0.9151 | 141.8351 | 0/0/6 | H |

### Components of each first job

Times in ms. T setup measures the interval from before binding to the end of tuning. It includes the previous three T columns. Each column has its own median, so adding the displayed medians can give a different result from the total.

| Application | Seed | Traffic | F bind | F run | T bind | T generate | T tune | T setup | T run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| labels | 29501743 | local | 0.00688 | 0.10817 | 0.00692 | 0.99094 | 13.93746 | 15.10081 | 0.14585 |
| labels | 29501743 | churn | 0.00460 | 0.27752 | 0.00358 | 0.96888 | 13.66427 | 14.64508 | 0.26223 |
| labels | 80731639 | local | 0.00460 | 0.10233 | 0.00365 | 0.96833 | 13.63729 | 14.60267 | 0.29304 |
| labels | 80731639 | churn | 0.00462 | 0.27940 | 0.00379 | 0.96588 | 13.64569 | 14.61952 | 0.26777 |
| shipping | 29501743 | local | 0.00927 | 0.14694 | 0.00815 | 0.34390 | 35.95858 | 36.30790 | 0.14871 |
| shipping | 29501743 | churn | 0.00856 | 0.14940 | 0.00625 | 0.34148 | 35.79675 | 36.14504 | 0.15102 |
| shipping | 80731639 | local | 0.00850 | 0.14485 | 0.00660 | 0.34317 | 35.99923 | 36.36350 | 0.14748 |
| shipping | 80731639 | churn | 0.00860 | 0.15090 | 0.00623 | 0.34244 | 35.84154 | 36.19160 | 0.15294 |
| restock | 29501743 | local | 0.01083 | 0.25002 | 0.00831 | 0.45948 | 62.63433 | 63.10250 | 0.26244 |
| restock | 29501743 | churn | 0.01083 | 0.26673 | 0.00823 | 0.45698 | 62.76608 | 63.23754 | 0.27217 |
| restock | 80731639 | local | 0.01252 | 0.27000 | 0.00850 | 0.47733 | 64.66523 | 65.14479 | 0.27265 |
| restock | 80731639 | churn | 0.01129 | 0.26542 | 0.00865 | 0.46408 | 62.64137 | 63.11052 | 0.27267 |
| events | 29501743 | local | 0.00494 | 0.09144 | 0.00390 | 0.79642 | 38.76206 | 39.56946 | 0.09256 |
| events | 29501743 | churn | 0.00460 | 0.09162 | 0.00358 | 0.79229 | 38.79108 | 39.59215 | 0.09281 |
| events | 80731639 | local | 0.00427 | 0.09108 | 0.00387 | 0.79473 | 38.69210 | 39.49235 | 0.09267 |
| events | 80731639 | churn | 0.00469 | 0.09162 | 0.00348 | 0.79790 | 38.70296 | 39.49421 | 0.09275 |
| dashboard | 29501743 | local | 0.01069 | 0.10573 | 0.00869 | 0.22119 | 17.35462 | 17.58312 | 0.10740 |
| dashboard | 29501743 | churn | 0.01035 | 0.11683 | 0.00829 | 0.22100 | 17.26412 | 17.49377 | 0.11856 |
| dashboard | 80731639 | local | 0.01013 | 0.11688 | 0.00800 | 0.21883 | 17.27229 | 17.50002 | 0.11829 |
| dashboard | 80731639 | churn | 0.01031 | 0.11390 | 0.00852 | 0.21960 | 17.26602 | 17.49531 | 0.11613 |

## Portable Python on 3.15.3

### Application and traffic totals

Times in ms sum individual job medians. The traffic rows split the same jobs. Both W/T/L columns count F wins, ties and losses versus the named method. A negative time saving means F took longer. The final three columns compare setup alone. F setup covers binding. T setup covers binding, generating samples and tuning. F still chooses a route inside the charged run.

| Group | Jobs | H | F | T | H/F | Saved vs H | W/T/L vs H | T/F | W/T/L vs T | F setup | T setup | Setup saved vs T |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| labels | 4 | 1.15894 | 0.79756 | 62.14267 | 1.4531 | 31.18% | 2/0/2 | 77.9158 | 4/0/0 | 0.02123 | 61.12208 | 99.97% |
| shipping | 4 | 0.54317 | 0.58419 | 144.62138 | 0.9298 | -7.55% | 0/0/4 | 247.5601 | 4/0/0 | 0.03779 | 144.05727 | 99.97% |
| restock | 4 | 0.96573 | 1.01150 | 227.25458 | 0.9547 | -4.74% | 0/0/4 | 224.6708 | 4/0/0 | 0.03902 | 226.27150 | 99.98% |
| events | 4 | 0.39190 | 0.41544 | 142.81938 | 0.9433 | -6.01% | 0/0/4 | 343.7807 | 4/0/0 | 0.02158 | 142.39979 | 99.98% |
| dashboard | 4 | 0.46775 | 0.51210 | 67.25744 | 0.9134 | -9.48% | 0/0/4 | 131.3355 | 4/0/0 | 0.04165 | 66.77113 | 99.94% |
| local | 10 | 1.76806 | 1.45267 | 322.40894 | 1.2171 | 17.84% | 2/0/8 | 221.9429 | 10/0/0 | 0.08243 | 320.75383 | 99.97% |
| churn | 10 | 1.75942 | 1.86812 | 321.68650 | 0.9418 | -6.18% | 0/0/10 | 172.1976 | 10/0/0 | 0.07883 | 319.86794 | 99.98% |
| All | 20 | 3.52748 | 3.32079 | 644.09544 | 1.0622 | 5.86% | 2/0/18 | 193.9585 | 20/0/0 | 0.16127 | 640.62177 | 99.97% |

### Every first job

The route for F comes from a separate check with a counted baseline. Reference means F dispatched to the existing function after binding. T choices count all six fresh selections. Times are in ms. W/T/L compares F against H within individual permutations. The last column lists methods with a strictly lower median than F before rounding.

| Application | Seed | Traffic | F route | T choices | H | F | T | H/F | T/F | W/T/L vs H | Faster than F |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| labels | 29501743 | local | map | configured ×6 | 0.28535 | 0.10496 | 15.34431 | 2.7187 | 146.1948 | 6/0/0 | — |
| labels | 29501743 | churn | reference | reference ×6 | 0.27706 | 0.29179 | 15.42381 | 0.9495 | 52.8590 | 0/0/6 | H |
| labels | 80731639 | local | map | reference ×6 | 0.30912 | 0.09794 | 15.68565 | 3.1563 | 160.1598 | 6/0/0 | — |
| labels | 80731639 | churn | reference | reference ×6 | 0.28740 | 0.30287 | 15.68890 | 0.9489 | 51.8000 | 0/0/6 | H |
| shipping | 29501743 | local | reference | reference ×6 | 0.13244 | 0.14256 | 35.74673 | 0.9290 | 250.7443 | 1/0/5 | H |
| shipping | 29501743 | churn | reference | reference ×6 | 0.13827 | 0.14838 | 36.52935 | 0.9319 | 246.1962 | 1/0/5 | H |
| shipping | 80731639 | local | reference | reference ×6 | 0.13371 | 0.14479 | 36.56206 | 0.9235 | 252.5153 | 0/0/6 | H |
| shipping | 80731639 | churn | reference | reference ×6 | 0.13875 | 0.14846 | 35.78323 | 0.9346 | 241.0327 | 2/0/4 | H |
| restock | 29501743 | local | reference | reference ×6 | 0.23846 | 0.25023 | 57.02042 | 0.9530 | 227.8729 | 1/0/5 | H |
| restock | 29501743 | churn | reference | reference ×6 | 0.24171 | 0.25285 | 56.75571 | 0.9559 | 224.4599 | 0/0/6 | H |
| restock | 80731639 | local | reference | reference ×6 | 0.24471 | 0.25713 | 56.77327 | 0.9517 | 220.7998 | 0/0/6 | H |
| restock | 80731639 | churn | reference | reference ×6 | 0.24085 | 0.25129 | 56.70519 | 0.9585 | 225.6550 | 0/0/6 | H |
| events | 29501743 | local | reference | reference ×6 | 0.10110 | 0.10633 | 36.30740 | 0.9508 | 341.4499 | 0/0/6 | H |
| events | 29501743 | churn | reference | reference ×6 | 0.09744 | 0.10383 | 35.28356 | 0.9384 | 339.8090 | 0/0/6 | H |
| events | 80731639 | local | reference | reference ×6 | 0.09646 | 0.10225 | 35.73958 | 0.9434 | 349.5314 | 0/0/6 | H |
| events | 80731639 | churn | reference | reference ×6 | 0.09690 | 0.10302 | 35.48883 | 0.9405 | 344.4816 | 0/0/6 | H |
| dashboard | 29501743 | local | reference | reference ×6 | 0.10817 | 0.11708 | 16.54269 | 0.9238 | 141.2897 | 1/0/5 | H |
| dashboard | 29501743 | churn | reference | reference ×6 | 0.11775 | 0.12869 | 16.35735 | 0.9150 | 127.1091 | 0/0/6 | H |
| dashboard | 80731639 | local | reference | reference ×6 | 0.11854 | 0.12940 | 16.68683 | 0.9161 | 128.9599 | 0/0/6 | H |
| dashboard | 80731639 | churn | reference | reference ×6 | 0.12329 | 0.13694 | 17.67056 | 0.9003 | 129.0411 | 1/0/5 | H |

### Components of each first job

Times in ms. T setup measures the interval from before binding to the end of tuning. It includes the previous three T columns. Each column has its own median, so adding the displayed medians can give a different result from the total.

| Application | Seed | Traffic | F bind | F run | T bind | T generate | T tune | T setup | T run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| labels | 29501743 | local | 0.00762 | 0.09925 | 0.00544 | 1.03404 | 14.15375 | 15.19642 | 0.14258 |
| labels | 29501743 | churn | 0.00471 | 0.28675 | 0.00363 | 1.03510 | 14.10921 | 15.14602 | 0.27848 |
| labels | 80731639 | local | 0.00465 | 0.09315 | 0.00360 | 1.05560 | 14.31813 | 15.38208 | 0.30829 |
| labels | 80731639 | churn | 0.00425 | 0.29867 | 0.00342 | 1.04600 | 14.34850 | 15.39756 | 0.28487 |
| shipping | 29501743 | local | 0.00873 | 0.13383 | 0.00750 | 0.32562 | 35.26865 | 35.61021 | 0.13604 |
| shipping | 29501743 | churn | 0.00983 | 0.13842 | 0.00654 | 0.33529 | 36.04283 | 36.38467 | 0.14444 |
| shipping | 80731639 | local | 0.00992 | 0.13408 | 0.00658 | 0.32812 | 36.08000 | 36.42190 | 0.14040 |
| shipping | 80731639 | churn | 0.00931 | 0.13992 | 0.00669 | 0.32910 | 35.30625 | 35.64050 | 0.14273 |
| restock | 29501743 | local | 0.00998 | 0.24040 | 0.00823 | 0.28206 | 56.48904 | 56.77790 | 0.24292 |
| restock | 29501743 | churn | 0.00971 | 0.24365 | 0.00756 | 0.27862 | 56.22154 | 56.50996 | 0.24552 |
| restock | 80731639 | local | 0.00965 | 0.24733 | 0.00742 | 0.27696 | 56.23898 | 56.52210 | 0.25052 |
| restock | 80731639 | churn | 0.00969 | 0.24248 | 0.00744 | 0.27808 | 56.17625 | 56.46154 | 0.24452 |
| events | 29501743 | local | 0.00660 | 0.09871 | 0.00379 | 0.68406 | 35.49996 | 36.20308 | 0.10431 |
| events | 29501743 | churn | 0.00533 | 0.09763 | 0.00406 | 0.68400 | 34.49475 | 35.18490 | 0.09879 |
| events | 80731639 | local | 0.00475 | 0.09725 | 0.00402 | 0.68069 | 34.96015 | 35.64108 | 0.09833 |
| events | 80731639 | churn | 0.00490 | 0.09769 | 0.00356 | 0.67281 | 34.69456 | 35.37073 | 0.09875 |
| dashboard | 29501743 | local | 0.01048 | 0.10679 | 0.00898 | 0.20452 | 16.22035 | 16.43448 | 0.10854 |
| dashboard | 29501743 | churn | 0.01000 | 0.11865 | 0.00831 | 0.20383 | 16.00831 | 16.23398 | 0.12127 |
| dashboard | 80731639 | local | 0.01006 | 0.12010 | 0.00906 | 0.20400 | 16.35448 | 16.56458 | 0.12219 |
| dashboard | 80731639 | churn | 0.01110 | 0.12608 | 0.00863 | 0.20829 | 17.31715 | 17.53808 | 0.13354 |

## Native integer subset on 3.13.18

One build took 249.25942 ms. One load took 35.24462 ms. The native library was 71536 bytes. The main table assumes the extension is already available.

### Application and traffic totals

Times in ms sum individual job medians. The traffic rows split the same jobs. Both W/T/L columns count F wins, ties and losses versus the named method. A negative time saving means F took longer. The final three columns compare setup alone. F setup covers binding. T setup covers binding, generating samples and tuning. F still chooses a route inside the charged run.

| Group | Jobs | H | F | T | H/F | Saved vs H | W/T/L vs H | T/F | W/T/L vs T | F setup | T setup | Setup saved vs T |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shipping | 4 | 0.57965 | 0.41642 | 105.10788 | 1.3920 | 28.16% | 2/0/2 | 252.4104 | 4/0/0 | 0.03410 | 104.71885 | 99.97% |
| restock | 4 | 1.05156 | 0.96852 | 209.76410 | 1.0857 | 7.90% | 2/0/2 | 216.5819 | 4/0/0 | 0.04725 | 208.67773 | 99.98% |
| dashboard | 4 | 0.46310 | 0.52758 | 63.35477 | 0.8778 | -13.92% | 0/0/4 | 120.0849 | 4/0/0 | 0.04471 | 62.89106 | 99.93% |
| local | 6 | 1.02110 | 0.72456 | 188.13523 | 1.4093 | 29.04% | 4/0/2 | 259.6534 | 6/0/0 | 0.06160 | 187.28650 | 99.97% |
| churn | 6 | 1.07321 | 1.18796 | 190.09152 | 0.9034 | -10.69% | 0/0/6 | 160.0154 | 6/0/0 | 0.06446 | 189.00115 | 99.97% |
| All | 12 | 2.09431 | 1.91252 | 378.22675 | 1.0951 | 8.68% | 4/0/8 | 197.7635 | 12/0/0 | 0.12606 | 376.28765 | 99.97% |

### Every first job

The route for F comes from a separate check with a counted baseline. Reference means F dispatched to the existing function after binding. T choices count all six fresh selections. Times are in ms. W/T/L compares F against H within individual permutations. The last column lists methods with a strictly lower median than F before rounding.

| Application | Seed | Traffic | F route | T choices | H | F | T | H/F | T/F | W/T/L vs H | Faster than F |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shipping | 29501743 | local | integer | integers ×6 | 0.14415 | 0.04619 | 26.17642 | 3.1208 | 566.7363 | 6/0/0 | — |
| shipping | 29501743 | churn | reference | reference ×6 | 0.14717 | 0.16400 | 26.36617 | 0.8974 | 160.7698 | 0/0/6 | H |
| shipping | 80731639 | local | integer | integers ×6 | 0.14221 | 0.04296 | 26.21831 | 3.3104 | 610.3243 | 6/0/0 | — |
| shipping | 80731639 | churn | reference | reference ×6 | 0.14613 | 0.16327 | 26.34698 | 0.8950 | 161.3696 | 0/0/6 | H |
| restock | 29501743 | local | integer | reference ×6 | 0.24775 | 0.18956 | 51.79048 | 1.3070 | 273.2106 | 6/0/0 | — |
| restock | 29501743 | churn | reference | reference ×6 | 0.26390 | 0.28242 | 51.78883 | 0.9344 | 183.3775 | 0/0/6 | H |
| restock | 80731639 | local | integer | reference ×6 | 0.25998 | 0.18783 | 52.18785 | 1.3841 | 277.8410 | 6/0/0 | — |
| restock | 80731639 | churn | reference | reference ×6 | 0.27994 | 0.30871 | 53.99694 | 0.9068 | 174.9124 | 0/0/6 | H |
| dashboard | 29501743 | local | integer | reference ×6 | 0.10988 | 0.13356 | 16.05781 | 0.8226 | 120.2270 | 0/0/6 | H |
| dashboard | 29501743 | churn | reference | reference ×6 | 0.11967 | 0.13744 | 15.94894 | 0.8707 | 116.0454 | 1/0/5 | H |
| dashboard | 80731639 | local | integer | reference ×6 | 0.11715 | 0.12446 | 15.70435 | 0.9412 | 126.1815 | 1/0/5 | H |
| dashboard | 80731639 | churn | integer | reference ×6 | 0.11642 | 0.13212 | 15.64367 | 0.8811 | 118.4005 | 0/0/6 | H |

### Components of each first job

Times in ms. T setup measures the interval from before binding to the end of tuning. It includes the previous three T columns. Each column has its own median, so adding the displayed medians can give a different result from the total.

| Application | Seed | Traffic | F bind | F run | T bind | T generate | T tune | T setup | T run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shipping | 29501743 | local | 0.00908 | 0.03760 | 0.00744 | 0.34315 | 25.78092 | 26.13108 | 0.04569 |
| shipping | 29501743 | churn | 0.00848 | 0.15610 | 0.00650 | 0.35202 | 25.85783 | 26.21750 | 0.14904 |
| shipping | 80731639 | local | 0.00821 | 0.03483 | 0.00662 | 0.34225 | 25.82092 | 26.17248 | 0.04550 |
| shipping | 80731639 | churn | 0.00833 | 0.15490 | 0.00660 | 0.34225 | 25.84631 | 26.19779 | 0.14915 |
| restock | 29501743 | local | 0.01052 | 0.17856 | 0.00846 | 0.45700 | 51.06360 | 51.53575 | 0.25723 |
| restock | 29501743 | churn | 0.01038 | 0.27185 | 0.00825 | 0.45904 | 51.04927 | 51.51756 | 0.26965 |
| restock | 80731639 | local | 0.01063 | 0.17744 | 0.00896 | 0.45790 | 51.45088 | 51.91354 | 0.26983 |
| restock | 80731639 | churn | 0.01573 | 0.29398 | 0.01010 | 0.48283 | 53.21392 | 53.71088 | 0.29115 |
| dashboard | 29501743 | local | 0.01285 | 0.12040 | 0.00950 | 0.22685 | 15.71344 | 15.94767 | 0.11021 |
| dashboard | 29501743 | churn | 0.01129 | 0.12635 | 0.00985 | 0.22596 | 15.58790 | 15.82877 | 0.12017 |
| dashboard | 80731639 | local | 0.01031 | 0.11398 | 0.00842 | 0.21985 | 15.35708 | 15.58598 | 0.11823 |
| dashboard | 80731639 | churn | 0.01025 | 0.12181 | 0.00867 | 0.21942 | 15.30254 | 15.52865 | 0.11583 |

### Paying to build and load for a single job

Add the measured one-time charge to the median for F and separately to T. H has no native setup. Times in ms. This is a projection for one use of a new build, including cases that ultimately selected the reference.

| Application | Seed | Traffic | H | F plus build and load | T plus build and load | H/F | T/F |
| --- | --- | --- | --- | --- | --- | --- | --- |
| shipping | 29501743 | local | 0.14415 | 284.55023 | 310.68046 | 0.000507 | 1.0918 |
| shipping | 29501743 | churn | 0.14717 | 284.66804 | 310.87021 | 0.000517 | 1.0920 |
| shipping | 80731639 | local | 0.14221 | 284.54700 | 310.72235 | 0.000500 | 1.0920 |
| shipping | 80731639 | churn | 0.14613 | 284.66731 | 310.85102 | 0.000513 | 1.0920 |
| restock | 29501743 | local | 0.24775 | 284.69360 | 336.29452 | 0.000870 | 1.1813 |
| restock | 29501743 | churn | 0.26390 | 284.78646 | 336.29288 | 0.000927 | 1.1809 |
| restock | 80731639 | local | 0.25998 | 284.69188 | 336.69190 | 0.000913 | 1.1827 |
| restock | 80731639 | churn | 0.27994 | 284.81275 | 338.50098 | 0.000983 | 1.1885 |
| dashboard | 29501743 | local | 0.10988 | 284.63760 | 300.56185 | 0.000386 | 1.0559 |
| dashboard | 29501743 | churn | 0.11967 | 284.64148 | 300.45298 | 0.000420 | 1.0555 |
| dashboard | 80731639 | local | 0.11715 | 284.62850 | 300.20840 | 0.000412 | 1.0547 |
| dashboard | 80731639 | churn | 0.11642 | 284.63617 | 300.14771 | 0.000409 | 1.0545 |

## Native integer subset on 3.15.3

One build took 270.93704 ms. One load took 42.18767 ms. The native library was 71536 bytes. The main table assumes the extension is already available.

### Application and traffic totals

Times in ms sum individual job medians. The traffic rows split the same jobs. Both W/T/L columns count F wins, ties and losses versus the named method. A negative time saving means F took longer. The final three columns compare setup alone. F setup covers binding. T setup covers binding, generating samples and tuning. F still chooses a route inside the charged run.

| Group | Jobs | H | F | T | H/F | Saved vs H | W/T/L vs H | T/F | W/T/L vs T | F setup | T setup | Setup saved vs T |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shipping | 4 | 0.54071 | 0.38894 | 104.57767 | 1.3902 | 28.07% | 2/0/2 | 268.8804 | 4/0/0 | 0.03271 | 104.20244 | 99.97% |
| restock | 4 | 0.98031 | 0.82254 | 192.08933 | 1.1918 | 16.09% | 2/0/2 | 233.5316 | 4/0/0 | 0.03998 | 191.21181 | 99.98% |
| dashboard | 4 | 0.46219 | 0.45473 | 57.62933 | 1.0164 | 1.61% | 3/0/1 | 126.7334 | 4/0/0 | 0.04037 | 57.18835 | 99.93% |
| local | 6 | 0.98742 | 0.58256 | 176.53069 | 1.6950 | 41.00% | 6/0/0 | 303.0245 | 6/0/0 | 0.05546 | 175.85188 | 99.97% |
| churn | 6 | 0.99579 | 1.08364 | 177.76565 | 0.9189 | -8.82% | 1/0/5 | 164.0442 | 6/0/0 | 0.05760 | 176.75073 | 99.97% |
| All | 12 | 1.98321 | 1.66621 | 354.29633 | 1.1903 | 15.98% | 7/0/5 | 212.6364 | 12/0/0 | 0.11306 | 352.60260 | 99.97% |

### Every first job

The route for F comes from a separate check with a counted baseline. Reference means F dispatched to the existing function after binding. T choices count all six fresh selections. Times are in ms. W/T/L compares F against H within individual permutations. The last column lists methods with a strictly lower median than F before rounding.

| Application | Seed | Traffic | F route | T choices | H | F | T | H/F | T/F | W/T/L vs H | Faster than F |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shipping | 29501743 | local | integer | integers ×6 | 0.13456 | 0.04310 | 26.11844 | 3.1218 | 605.9330 | 6/0/0 | — |
| shipping | 29501743 | churn | reference | reference ×6 | 0.13583 | 0.15369 | 26.24560 | 0.8838 | 170.7725 | 0/0/6 | H |
| shipping | 80731639 | local | integer | integers ×6 | 0.13396 | 0.03975 | 26.05475 | 3.3700 | 655.4654 | 6/0/0 | — |
| shipping | 80731639 | churn | reference | reference ×6 | 0.13635 | 0.15240 | 26.15887 | 0.8947 | 171.6512 | 0/0/6 | H |
| restock | 29501743 | local | integer | integers ×6 | 0.24102 | 0.14706 | 47.37738 | 1.6389 | 322.1581 | 6/0/0 | — |
| restock | 29501743 | churn | reference | reference ×6 | 0.24175 | 0.25954 | 47.42975 | 0.9315 | 182.7444 | 0/0/6 | H |
| restock | 80731639 | local | integer | integers ×6 | 0.24940 | 0.14642 | 48.14556 | 1.7033 | 328.8261 | 6/0/0 | — |
| restock | 80731639 | churn | reference | reference ×6 | 0.24815 | 0.26952 | 49.13665 | 0.9207 | 182.3113 | 0/0/6 | H |
| dashboard | 29501743 | local | integer | integers ×6 | 0.10815 | 0.10292 | 14.45542 | 1.0508 | 140.4577 | 6/0/0 | — |
| dashboard | 29501743 | churn | reference | reference ×6 | 0.11740 | 0.13385 | 14.37756 | 0.8770 | 107.4123 | 0/0/6 | H |
| dashboard | 80731639 | local | integer | integers ×6 | 0.12033 | 0.10331 | 14.37915 | 1.1648 | 139.1811 | 6/0/0 | — |
| dashboard | 80731639 | churn | integer | reference ×6 | 0.11631 | 0.11465 | 14.41721 | 1.0145 | 125.7541 | 4/0/2 | — |

### Components of each first job

Times in ms. T setup measures the interval from before binding to the end of tuning. It includes the previous three T columns. Each column has its own median, so adding the displayed medians can give a different result from the total.

| Application | Seed | Traffic | F bind | F run | T bind | T generate | T tune | T setup | T run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shipping | 29501743 | local | 0.00831 | 0.03504 | 0.00765 | 0.32604 | 25.73927 | 26.07262 | 0.04604 |
| shipping | 29501743 | churn | 0.00831 | 0.14550 | 0.00673 | 0.32642 | 25.77521 | 26.10575 | 0.14000 |
| shipping | 80731639 | local | 0.00804 | 0.03171 | 0.00650 | 0.32533 | 25.67104 | 26.00442 | 0.04596 |
| shipping | 80731639 | churn | 0.00804 | 0.14421 | 0.00654 | 0.32462 | 25.68838 | 26.01965 | 0.13937 |
| restock | 29501743 | local | 0.00950 | 0.13758 | 0.00750 | 0.27658 | 46.90254 | 47.18831 | 0.18960 |
| restock | 29501743 | churn | 0.00950 | 0.24998 | 0.00748 | 0.27835 | 46.90273 | 47.18529 | 0.24481 |
| restock | 80731639 | local | 0.00933 | 0.13787 | 0.00817 | 0.27658 | 47.67127 | 47.95383 | 0.19196 |
| restock | 80731639 | churn | 0.01165 | 0.25829 | 0.00815 | 0.28731 | 48.58721 | 48.88437 | 0.25244 |
| dashboard | 29501743 | local | 0.01040 | 0.09250 | 0.00873 | 0.20344 | 14.14315 | 14.35542 | 0.09981 |
| dashboard | 29501743 | churn | 0.01010 | 0.12410 | 0.00915 | 0.20375 | 14.04508 | 14.25702 | 0.12042 |
| dashboard | 80731639 | local | 0.00987 | 0.09333 | 0.00810 | 0.20421 | 14.06354 | 14.27727 | 0.10200 |
| dashboard | 80731639 | churn | 0.01000 | 0.10460 | 0.00877 | 0.20365 | 14.08406 | 14.29865 | 0.11856 |

### Paying to build and load for a single job

Add the measured one-time charge to the median for F and separately to T. H has no native setup. Times in ms. This is a projection for one use of a new build, including cases that ultimately selected the reference.

| Application | Seed | Traffic | H | F plus build and load | T plus build and load | H/F | T/F |
| --- | --- | --- | --- | --- | --- | --- | --- |
| shipping | 29501743 | local | 0.13456 | 313.16781 | 339.24315 | 0.000430 | 1.0833 |
| shipping | 29501743 | churn | 0.13583 | 313.27840 | 339.37031 | 0.000434 | 1.0833 |
| shipping | 80731639 | local | 0.13396 | 313.16446 | 339.17946 | 0.000428 | 1.0831 |
| shipping | 80731639 | churn | 0.13635 | 313.27710 | 339.28358 | 0.000435 | 1.0830 |
| restock | 29501743 | local | 0.24102 | 313.27177 | 360.50208 | 0.000769 | 1.1508 |
| restock | 29501743 | churn | 0.24175 | 313.38425 | 360.55446 | 0.000771 | 1.1505 |
| restock | 80731639 | local | 0.24940 | 313.27112 | 361.27027 | 0.000796 | 1.1532 |
| restock | 80731639 | churn | 0.24815 | 313.39423 | 362.26135 | 0.000792 | 1.1559 |
| dashboard | 29501743 | local | 0.10815 | 313.22762 | 327.58013 | 0.000345 | 1.0458 |
| dashboard | 29501743 | churn | 0.11740 | 313.25856 | 327.50227 | 0.000375 | 1.0455 |
| dashboard | 80731639 | local | 0.12033 | 313.22802 | 327.50385 | 0.000384 | 1.0456 |
| dashboard | 80731639 | churn | 0.11631 | 313.23935 | 327.54192 | 0.000371 | 1.0457 |
