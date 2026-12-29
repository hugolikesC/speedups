# Process launch at normal priority, second session

This [repeat](REPEAT-PLAN.md) uses the downloaded binary with identical bytes. The Python 3.15 block ran first. The tables keep Python 3.13 first for comparison with the [original study](RESULTS.md). The one-time build cost below comes from the original build. No rebuild is charged to these launches.

**Command met all 16 required comparisons.**

Command is a prebuilt standalone Go executable. It reads the inputs, scans headings, writes the complete JSON answer and exits. The four controls are separate Python commands. Native includes a prebuilt C extension. Lean reduces imports and uses a dedicated output path. Both sets of comparisons use the same Go executable on one Apple Silicon Mac.

The [plan](PLAN.md) requires a paired median of at least 1.20 and at least 16 wins in 20 rounds against each control on Folder and Separate with each Python build. Each comparison must independently clear both requirements. Zip and Home are secondary.

## Work and setup

| Task | Files | Input bytes | Headings | JSON bytes |
| --- | ---: | ---: | ---: | ---: |
| Folder | 500 | 1,926,153 | 1,906 | 103,220 |
| Separate | 150 | 2,600,090 | 19,130 | 381,412 |
| Zip | 500 | 1,926,153 | 1,906 | 103,220 |
| Home | 1 | 1,720 | 2 | 78 |

Folder and Zip read the same notes from the first Galaxy release. Separate uses 15 newly written templates, each rendered ten ways. It tests designed layouts. Home is one existing short note.

One local build took 8400.293 ms using go version go1.27.5 darwin/arm64. The executable contains 1,928,626 bytes. The compiler can reuse local caches. Download, build, installation and staging inputs are separate from the launch cost. Filesystem caches can persist across children.

## Matched launches

Durations are median milliseconds with minimum and maximum in parentheses. Divide the control by Command within each round, then take the median. Ratios above one favor Command. W/T/L counts its wins, ties and losses. A dash indicates an incomplete comparison. The Command measurements for a task are reused across its four table rows.

### Controls on CPython 3.13.18

| Task | Control | Control ms | Command ms | Paired median | Ratio range | W/T/L | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Folder | Reference | 123.077 (100.929–287.374) | 46.574 (37.733–78.820) | 2.5908 | 1.5616–4.3083 | 20/0/0 | pass |
| Folder | DL | 121.803 (100.941–170.430) | 46.574 (37.733–78.820) | 2.6653 | 1.5520–2.9682 | 20/0/0 | pass |
| Folder | Native | 111.933 (98.172–153.484) | 46.574 (37.733–78.820) | 2.3785 | 1.5772–2.6520 | 20/0/0 | pass |
| Folder | Lean | 96.989 (83.072–133.340) | 46.574 (37.733–78.820) | 2.0562 | 1.4612–2.4091 | 20/0/0 | pass |
| Separate | Reference | 123.241 (109.173–174.436) | 32.367 (24.165–47.759) | 3.7548 | 3.0586–5.3593 | 20/0/0 | pass |
| Separate | DL | 134.362 (114.864–177.060) | 32.367 (24.165–47.759) | 3.9023 | 3.2427–6.1286 | 20/0/0 | pass |
| Separate | Native | 108.086 (88.980–135.990) | 32.367 (24.165–47.759) | 3.1922 | 2.6641–4.7020 | 20/0/0 | pass |
| Separate | Lean | 114.548 (95.974–157.126) | 32.367 (24.165–47.759) | 3.3635 | 2.7425–5.0196 | 20/0/0 | pass |
| Zip | Reference | 125.057 (108.831–173.932) | 48.824 (41.714–62.764) | 2.4771 | 2.0640–3.1902 | 20/0/0 | secondary |
| Zip | DL | 122.860 (103.184–170.384) | 48.824 (41.714–62.764) | 2.5180 | 1.8665–3.1251 | 20/0/0 | secondary |
| Zip | Native | 119.469 (105.427–190.991) | 48.824 (41.714–62.764) | 2.5348 | 1.8371–3.5031 | 20/0/0 | secondary |
| Zip | Lean | 96.614 (77.264–122.431) | 48.824 (41.714–62.764) | 1.9371 | 1.5588–2.2935 | 20/0/0 | secondary |
| Home | Reference | 73.349 (64.074–135.628) | 16.074 (12.959–22.312) | 4.5679 | 3.7321–6.0787 | 20/0/0 | secondary |
| Home | DL | 72.016 (64.167–126.567) | 16.074 (12.959–22.312) | 4.5618 | 3.6582–5.8306 | 20/0/0 | secondary |
| Home | Native | 70.339 (63.837–113.560) | 16.074 (12.959–22.312) | 4.6637 | 3.8767–5.5896 | 20/0/0 | secondary |
| Home | Lean | 60.438 (50.682–93.269) | 16.074 (12.959–22.312) | 3.8107 | 3.1027–4.9037 | 20/0/0 | secondary |

### Controls on CPython 3.15.3

| Task | Control | Control ms | Command ms | Paired median | Ratio range | W/T/L | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Folder | Reference | 60.054 (51.657–110.367) | 24.911 (20.613–141.281) | 2.4135 | 0.5043–3.2615 | 19/0/1 | pass |
| Folder | DL | 58.388 (48.349–104.914) | 24.911 (20.613–141.281) | 2.3709 | 0.5535–2.7089 | 19/0/1 | pass |
| Folder | Native | 59.281 (49.002–105.965) | 24.911 (20.613–141.281) | 2.3377 | 0.4625–2.7481 | 19/0/1 | pass |
| Folder | Lean | 49.170 (43.360–86.798) | 24.911 (20.613–141.281) | 2.0095 | 0.4126–2.3524 | 19/0/1 | pass |
| Separate | Reference | 66.206 (57.381–116.566) | 19.335 (14.824–35.880) | 3.4998 | 2.6460–3.9867 | 20/0/0 | pass |
| Separate | DL | 66.231 (60.339–121.493) | 19.335 (14.824–35.880) | 3.5642 | 2.5253–4.4817 | 20/0/0 | pass |
| Separate | Native | 56.245 (47.974–107.403) | 19.335 (14.824–35.880) | 2.7902 | 1.9109–3.9690 | 20/0/0 | pass |
| Separate | Lean | 58.782 (48.962–92.578) | 19.335 (14.824–35.880) | 2.9730 | 2.4106–3.7379 | 20/0/0 | pass |
| Zip | Reference | 70.160 (55.182–113.055) | 28.478 (22.525–60.718) | 2.4217 | 1.6609–4.0830 | 20/0/0 | secondary |
| Zip | DL | 68.695 (55.401–122.033) | 28.478 (22.525–60.718) | 2.3898 | 1.6973–3.3392 | 20/0/0 | secondary |
| Zip | Native | 70.819 (60.276–127.078) | 28.478 (22.525–60.718) | 2.5131 | 1.8746–3.1601 | 20/0/0 | secondary |
| Zip | Lean | 54.033 (40.875–94.888) | 28.478 (22.525–60.718) | 1.8459 | 1.0750–2.6164 | 20/0/0 | secondary |
| Home | Reference | 40.304 (31.637–73.736) | 9.494 (7.215–26.341) | 4.1825 | 2.7993–5.6992 | 20/0/0 | secondary |
| Home | DL | 38.584 (31.320–61.459) | 9.494 (7.215–26.341) | 4.0802 | 2.2063–5.3346 | 20/0/0 | secondary |
| Home | Native | 39.250 (33.408–61.736) | 9.494 (7.215–26.341) | 4.1269 | 2.2385–5.5703 | 20/0/0 | secondary |
| Home | Lean | 32.146 (25.007–49.071) | 9.494 (7.215–26.341) | 3.3552 | 1.8274–4.0196 | 20/0/0 | secondary |

## Correctness and scope

All 800 measured launches produced the complete expected output bytes.

This comparison changes the executable, language runtime, file handling, scanner and serializer together. It does not isolate a single source of savings. The results describe a standalone heading index for this grammar, these files and this host. They say nothing directly about startup of Obsidian itself. See the [checks and reproduction steps](README.md).
