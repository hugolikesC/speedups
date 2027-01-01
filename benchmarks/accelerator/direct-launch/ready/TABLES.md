# Standard launcher already imported

CPython 3.15.3. The [follow-up plan](PLAN.md) changes the parent state for both launchers. First answer still charges the direct import. The standard import finds an existing module. Whole process includes the early import on both sides. The [audit](../audit.py) also checks the original output digests, programs and schedules. [Results](../RESULTS.md) · [Recorded observations](measurements)

| Clock | Turn 1 | Turn 2 | Both | Both >2× | Both >10× | Floor | Decision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| First answer | 1.03708 | 1.0748 | 18 | 0 | 0 | 1.00899 | miss |
| First call | 1.08926 | 1.13602 | 23 | 0 | 0 | 1.02731 | miss |
| Whole process | 1.01374 | 1.01305 | 13 | 0 | 0 | 1.00372 | miss |

Times are milliseconds per job. Ratios divide standard by direct. Both counts strict wins on the same jobs in both turns. Floor is the lowest family total ratio across both turns.

| Clock | Group | Standard 1 | Direct 1 | Standard 2 | Direct 2 | Ratio 1 | Ratio 2 | Both | Worst |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| First answer | All | 11.7332 | 11.3137 | 12.0887 | 11.2474 | 1.03708 | 1.0748 | 18 | 0.967038 py-binary turn 1 |
| First answer | Utilities | 7.28041 | 6.87629 | 8.29872 | 7.46875 | 1.05877 | 1.11113 | 13 | 0.97057 copy turn 2 |
| First answer | Python jobs | 31.2332 | 30.9549 | 29.6426 | 28.7417 | 1.00899 | 1.03134 | 1 | 0.967038 py-binary turn 1 |
| First answer | FirstStep | 10.0443 | 9.42184 | 9.69498 | 8.86769 | 1.06606 | 1.09329 | 4 | 1.01695 fs-changes turn 1 |
| First call | All | 11.7327 | 10.7712 | 12.0883 | 10.6409 | 1.08926 | 1.13602 | 23 | 0.984415 py-binary turn 1 |
| First call | Utilities | 7.27994 | 6.33104 | 8.29829 | 6.84258 | 1.14988 | 1.21274 | 16 | 1.0669 nonzero turn 1 |
| First call | Python jobs | 31.2327 | 30.4024 | 29.6422 | 28.1674 | 1.02731 | 1.05236 | 3 | 0.984415 py-binary turn 1 |
| First call | FirstStep | 10.0438 | 8.90077 | 9.69451 | 8.30783 | 1.12842 | 1.16691 | 4 | 1.07613 fs-changes turn 1 |
| Whole process | All | 54.4619 | 53.7236 | 55.7846 | 55.0659 | 1.01374 | 1.01305 | 13 | 0.894759 compare turn 2 |
| Whole process | Utilities | 49.3425 | 49.1598 | 51.7673 | 51.2991 | 1.00372 | 1.00913 | 9 | 0.894759 compare turn 2 |
| Whole process | Python jobs | 76.3497 | 74.0042 | 71.8838 | 71.2935 | 1.03169 | 1.00828 | 1 | 0.975832 py-binary turn 1 |
| Whole process | FirstStep | 53.0513 | 51.6985 | 55.7544 | 53.9057 | 1.02617 | 1.0343 | 3 | 0.996555 fs-range turn 2 |

## Lower ratio over the two turns

| Job | First answer | First call | Whole process |
| --- | ---: | ---: | ---: |
| exit | 1.00187 | 1.08733 | 0.990157 |
| nonzero | 0.982465 | 1.0669 | 1.00461 |
| echo | 1.07792 | 1.17142 | 0.993314 |
| format | 1.06125 | 1.1531 | 1.00531 |
| name | 1.17468 | 1.26897 | 1.02087 |
| directory | 1.06501 | 1.15423 | 1.00246 |
| copy | 0.97057 | 1.08371 | 0.934587 |
| count | 1.08186 | 1.16986 | 1.00578 |
| head | 1.09934 | 1.1869 | 1.03491 |
| tail | 1.02928 | 1.11314 | 1.01847 |
| columns | 1.01923 | 1.10704 | 1.01571 |
| filter | 0.999862 | 1.07329 | 0.994334 |
| sort | 1.02537 | 1.10373 | 0.955797 |
| sum | 1.06418 | 1.13333 | 0.985935 |
| substitute | 1.0234 | 1.11401 | 1.00893 |
| compare | 1.02934 | 1.12149 | 0.894759 |
| py-output | 1.06335 | 1.0845 | 1.02743 |
| py-count | 0.999832 | 1.01691 | 0.999758 |
| py-binary | 0.967038 | 0.984415 | 0.975832 |
| py-error | 0.997491 | 1.01493 | 0.992297 |
| fs-range | 1.05031 | 1.1098 | 0.996555 |
| fs-step | 1.12383 | 1.19892 | 1.03188 |
| fs-changes | 1.01695 | 1.07613 | 1.00376 |
| fs-marks | 1.05126 | 1.11102 | 1.00528 |
