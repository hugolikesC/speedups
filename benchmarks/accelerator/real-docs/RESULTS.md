# First-use heading indexes on public Markdown

Each observation ran in a fresh process on one arm64 Mac with CPython 3.13.18 or 3.15.3. Each method has 6 scheduled observations per task and build. The clock includes importing Speedups where applicable, path resolution and the complete returned index. Text and events were already in memory. Interpreter startup, document loading, link discovery and verification are excluded.

All retains every resolved occurrence. Unique keeps the first occurrence per normalized target. The [audit](AUDIT.md) documents the different input sizes. The [plan](PLAN.md) fixes the comparisons. Results reflect one project and can vary with machine state.

## Primary comparison on All

Ratios divide the reference median by the compared method median. Above one favors the method. W/T/L counts paired wins, ties and losses of the method before rounding.

| Python | Reference | Method | Ratio | W/T/L |
| --- | --- | --- | --- | --- |
| 3.13.18 | Direct | Portable | 2.20831 | 6/0/0 |
| 3.15.3 | Direct | Portable | 2.22894 | 6/0/0 |

## Times and control comparisons

The time columns show minimum, median and maximum in milliseconds. Dictionary uses a one-pass table. Cache wraps only the second step. Indexed also exploits repeated literal destinations within one source.

| Python | Task | Method | Min ms | Median ms | Max ms | Direct/x | W/T/L | Dictionary/x | W/T/L | Cache/x | W/T/L | Indexed/x | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | All | Direct | 35.27333 | 35.55552 | 36.79454 | — | — | 0.43416 | 0/0/6 | 0.44463 | 0/0/6 | 0.38376 | 0/0/6 |
| 3.13.18 | All | Dictionary | 15.18954 | 15.43665 | 17.00737 | 2.30332 | 6/0/0 | — | — | 1.02412 | 4/0/2 | 0.88392 | 0/0/6 |
| 3.13.18 | All | Cache | 15.36379 | 15.80892 | 17.02850 | 2.24908 | 6/0/0 | 0.97645 | 2/0/4 | — | — | 0.86311 | 0/0/6 |
| 3.13.18 | All | Portable | 15.94187 | 16.10081 | 17.64746 | 2.20831 | 6/0/0 | 0.95875 | 1/0/5 | 0.98187 | 1/0/5 | 0.84746 | 0/0/6 |
| 3.13.18 | All | Bundled | 15.97408 | 16.65200 | 291.60375 | 2.13521 | 5/0/1 | 0.92701 | 1/0/5 | 0.94937 | 1/0/5 | 0.81941 | 0/0/6 |
| 3.13.18 | All | Indexed | 13.49450 | 13.64477 | 14.48692 | 2.60580 | 6/0/0 | 1.13132 | 6/0/0 | 1.15861 | 6/0/0 | — | — |
| 3.13.18 | Unique | Direct | 13.21896 | 13.57529 | 14.52979 | — | — | 0.98389 | 3/0/3 | 0.99426 | 4/0/2 | 0.95107 | 0/0/6 |
| 3.13.18 | Unique | Dictionary | 13.32021 | 13.35660 | 13.95125 | 1.01637 | 3/0/3 | — | — | 1.01054 | 4/0/2 | 0.96665 | 2/0/4 |
| 3.13.18 | Unique | Cache | 13.31817 | 13.49740 | 14.29667 | 1.00577 | 2/0/4 | 0.98957 | 2/0/4 | — | — | 0.95656 | 2/0/4 |
| 3.13.18 | Unique | Portable | 13.87046 | 14.00248 | 15.91458 | 0.96949 | 0/0/6 | 0.95387 | 1/0/5 | 0.96393 | 0/0/6 | 0.92206 | 0/0/6 |
| 3.13.18 | Unique | Bundled | 13.99142 | 14.31506 | 16.19442 | 0.94832 | 0/0/6 | 0.93305 | 0/0/6 | 0.94288 | 0/0/6 | 0.90192 | 0/0/6 |
| 3.13.18 | Unique | Indexed | 12.68025 | 12.91110 | 13.97975 | 1.05144 | 6/0/0 | 1.03451 | 4/0/2 | 1.04541 | 4/0/2 | — | — |
| 3.15.3 | All | Direct | 34.88933 | 35.01810 | 35.07954 | — | — | 0.43531 | 0/0/6 | 0.43356 | 0/0/6 | 0.38386 | 0/0/6 |
| 3.15.3 | All | Dictionary | 15.03971 | 15.24362 | 16.00358 | 2.29723 | 6/0/0 | — | — | 0.99598 | 2/0/4 | 0.88182 | 0/0/6 |
| 3.15.3 | All | Cache | 15.06779 | 15.18231 | 16.22900 | 2.30651 | 6/0/0 | 1.00404 | 4/0/2 | — | — | 0.88539 | 0/0/6 |
| 3.15.3 | All | Portable | 15.64400 | 15.71069 | 16.03958 | 2.22894 | 6/0/0 | 0.97027 | 1/0/5 | 0.96637 | 1/0/5 | 0.85561 | 0/0/6 |
| 3.15.3 | All | Bundled | 15.86379 | 15.97006 | 275.21304 | 2.19273 | 5/0/1 | 0.95451 | 1/0/5 | 0.95067 | 0/0/6 | 0.84171 | 0/0/6 |
| 3.15.3 | All | Indexed | 13.36121 | 13.44221 | 13.48746 | 2.60509 | 6/0/0 | 1.13401 | 6/0/0 | 1.12945 | 6/0/0 | — | — |
| 3.15.3 | Unique | Direct | 13.04133 | 13.38096 | 14.70758 | — | — | 0.99173 | 3/0/3 | 1.03577 | 5/0/1 | 0.94383 | 1/0/5 |
| 3.15.3 | Unique | Dictionary | 13.18538 | 13.27025 | 13.62075 | 1.00834 | 3/0/3 | — | — | 1.04441 | 5/0/1 | 0.95170 | 1/0/5 |
| 3.15.3 | Unique | Cache | 13.27025 | 13.85954 | 14.94196 | 0.96547 | 1/0/5 | 0.95748 | 1/0/5 | — | — | 0.91124 | 0/0/6 |
| 3.15.3 | Unique | Portable | 13.65133 | 13.72877 | 15.49662 | 0.97467 | 1/0/5 | 0.96660 | 0/0/6 | 1.00953 | 2/0/4 | 0.91992 | 0/0/6 |
| 3.15.3 | Unique | Bundled | 13.90667 | 14.10048 | 15.13567 | 0.94897 | 1/0/5 | 0.94112 | 0/0/6 | 0.98291 | 2/0/4 | 0.89567 | 0/0/6 |
| 3.15.3 | Unique | Indexed | 12.57425 | 12.62935 | 14.69492 | 1.05951 | 5/0/1 | 1.05075 | 5/0/1 | 1.09741 | 6/0/0 | — | — |

## Failures

All scheduled calls returned the exact complete ordered index.

## Individual observations

Values are integer nanoseconds. Failed calls show a status instead.

| Python | Task | Method | Round 0 | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | All | Direct | 35426167 | 35684875 | 36794541 | 35273333 | 35747750 | 35359334 |
| 3.13.18 | All | Dictionary | 15407750 | 15465542 | 17007375 | 15261042 | 15189542 | 15753125 |
| 3.13.18 | All | Cache | 16217000 | 17028500 | 16670458 | 15363792 | 15400834 | 15376917 |
| 3.13.18 | All | Portable | 15941875 | 17647459 | 16746208 | 16193000 | 16001792 | 16008625 |
| 3.13.18 | All | Bundled | 291603750 | 20029834 | 16660125 | 16643875 | 16079083 | 15974083 |
| 3.13.18 | All | Indexed | 14431584 | 14486916 | 13551916 | 13699042 | 13590500 | 13494500 |
| 3.13.18 | Unique | Direct | 13245916 | 14529791 | 14035917 | 13218959 | 13904666 | 13222833 |
| 3.13.18 | Unique | Dictionary | 13377250 | 13329125 | 13418708 | 13335958 | 13320208 | 13951250 |
| 3.13.18 | Unique | Cache | 13318166 | 13464375 | 14296666 | 13463625 | 13530417 | 13800042 |
| 3.13.18 | Unique | Portable | 13870458 | 15322250 | 15914584 | 14066584 | 13938375 | 13904333 |
| 3.13.18 | Unique | Bundled | 14012500 | 16194416 | 14602125 | 13991417 | 15838416 | 14028000 |
| 3.13.18 | Unique | Indexed | 13061000 | 13979750 | 12761208 | 12680250 | 13560834 | 12712000 |
| 3.15.3 | All | Direct | 35037083 | 34999125 | 35076583 | 35079542 | 34889334 | 34912375 |
| 3.15.3 | All | Dictionary | 15156708 | 15039708 | 15313125 | 15343500 | 15174125 | 16003584 |
| 3.15.3 | All | Cache | 16229000 | 15214250 | 15150375 | 15289417 | 15145958 | 15067792 |
| 3.15.3 | All | Portable | 16039584 | 15687125 | 15809958 | 15728875 | 15692500 | 15644000 |
| 3.15.3 | All | Bundled | 275213042 | 15863791 | 15998041 | 16138250 | 15876916 | 15942084 |
| 3.15.3 | All | Indexed | 13387500 | 13472000 | 13487458 | 13441875 | 13361208 | 13442542 |
| 3.15.3 | Unique | Direct | 13175083 | 13041333 | 13209541 | 14707583 | 14587541 | 13552375 |
| 3.15.3 | Unique | Dictionary | 13185375 | 13283209 | 13620750 | 13271583 | 13268917 | 13191042 |
| 3.15.3 | Unique | Cache | 13270250 | 13278667 | 13912417 | 14684458 | 14941958 | 13806667 |
| 3.15.3 | Unique | Portable | 13691083 | 13672250 | 14965542 | 13766458 | 15496625 | 13651334 |
| 3.15.3 | Unique | Bundled | 14185375 | 13967375 | 13906667 | 14196833 | 15135667 | 14015583 |
| 3.15.3 | Unique | Indexed | 12610250 | 12646458 | 12638667 | 12574250 | 14694917 | 12620042 |
