# Indexing Markdown from process launch through exit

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
| Folder | Reference | 108.283 (62.967–222.448) | 38.986 (23.325–91.357) | 2.6962 | 2.0055–3.1835 | 20/0/0 | pass |
| Folder | DL | 102.175 (60.459–190.519) | 38.986 (23.325–91.357) | 2.6643 | 1.9796–3.2792 | 20/0/0 | pass |
| Folder | Native | 102.380 (59.568–190.354) | 38.986 (23.325–91.357) | 2.5117 | 1.8109–3.0751 | 20/0/0 | pass |
| Folder | Lean | 91.584 (49.130–142.932) | 38.986 (23.325–91.357) | 2.2426 | 1.5625–2.7640 | 20/0/0 | pass |
| Separate | Reference | 109.268 (64.242–214.395) | 23.975 (13.748–49.669) | 4.4053 | 3.4155–5.5281 | 20/0/0 | pass |
| Separate | DL | 130.022 (73.880–296.481) | 23.975 (13.748–49.669) | 4.9155 | 3.7825–6.2000 | 20/0/0 | pass |
| Separate | Native | 92.033 (51.072–167.606) | 23.975 (13.748–49.669) | 3.5461 | 2.5282–5.1068 | 20/0/0 | pass |
| Separate | Lean | 103.025 (56.239–164.931) | 23.975 (13.748–49.669) | 3.9347 | 3.0571–5.2533 | 20/0/0 | pass |
| Zip | Reference | 107.955 (62.698–170.989) | 44.111 (24.587–71.715) | 2.4364 | 2.2744–2.8329 | 20/0/0 | secondary |
| Zip | DL | 108.060 (63.076–157.419) | 44.111 (24.587–71.715) | 2.4050 | 1.9639–2.8072 | 20/0/0 | secondary |
| Zip | Native | 106.886 (66.201–165.898) | 44.111 (24.587–71.715) | 2.4530 | 1.8912–3.1192 | 20/0/0 | secondary |
| Zip | Lean | 85.205 (54.120–127.254) | 44.111 (24.587–71.715) | 1.9518 | 1.5925–2.8791 | 20/0/0 | secondary |
| Home | Reference | 63.994 (44.832–105.524) | 13.596 (10.108–23.834) | 4.7048 | 3.1230–6.3246 | 20/0/0 | secondary |
| Home | DL | 64.115 (46.754–118.062) | 13.596 (10.108–23.834) | 4.7832 | 2.7620–7.0761 | 20/0/0 | secondary |
| Home | Native | 66.058 (46.017–90.327) | 13.596 (10.108–23.834) | 4.8398 | 3.3544–6.3074 | 20/0/0 | secondary |
| Home | Lean | 51.695 (36.297–73.793) | 13.596 (10.108–23.834) | 3.9189 | 2.4804–5.1973 | 20/0/0 | secondary |

### Controls on CPython 3.15.3

| Task | Control | Control ms | Command ms | Paired median | Ratio range | W/T/L | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Folder | Reference | 110.510 (95.044–167.321) | 49.640 (38.379–71.027) | 2.2128 | 1.8517–2.8855 | 20/0/0 | pass |
| Folder | DL | 113.827 (94.654–148.840) | 49.640 (38.379–71.027) | 2.2578 | 1.7759–3.1116 | 20/0/0 | pass |
| Folder | Native | 108.365 (96.532–205.124) | 49.640 (38.379–71.027) | 2.2301 | 1.7958–3.1068 | 20/0/0 | pass |
| Folder | Lean | 97.206 (78.249–133.721) | 49.640 (38.379–71.027) | 1.9719 | 1.6299–2.5243 | 20/0/0 | pass |
| Separate | Reference | 120.513 (101.532–166.156) | 31.619 (23.305–40.276) | 4.1518 | 2.7603–5.3498 | 20/0/0 | pass |
| Separate | DL | 124.145 (103.073–165.273) | 31.619 (23.305–40.276) | 4.0137 | 2.8765–5.4383 | 20/0/0 | pass |
| Separate | Native | 101.640 (87.382–133.817) | 31.619 (23.305–40.276) | 3.4816 | 2.6463–4.4019 | 20/0/0 | pass |
| Separate | Lean | 105.498 (87.845–139.977) | 31.619 (23.305–40.276) | 3.5084 | 2.5162–4.6372 | 20/0/0 | pass |
| Zip | Reference | 118.099 (105.075–181.360) | 53.633 (40.994–63.925) | 2.3232 | 1.9026–2.8761 | 20/0/0 | secondary |
| Zip | DL | 124.660 (102.855–183.833) | 53.633 (40.994–63.925) | 2.3649 | 1.8733–3.2291 | 20/0/0 | secondary |
| Zip | Native | 122.870 (100.767–163.864) | 53.633 (40.994–63.925) | 2.3389 | 1.9561–2.7913 | 20/0/0 | secondary |
| Zip | Lean | 94.964 (69.151–122.333) | 53.633 (40.994–63.925) | 1.7171 | 1.4551–2.1461 | 20/0/0 | secondary |
| Home | Reference | 72.200 (57.872–105.699) | 17.538 (13.220–28.583) | 4.2873 | 2.6520–6.0523 | 20/0/0 | secondary |
| Home | DL | 71.172 (57.746–103.054) | 17.538 (13.220–28.583) | 4.2950 | 2.3344–5.6171 | 20/0/0 | secondary |
| Home | Native | 71.120 (58.023–102.317) | 17.538 (13.220–28.583) | 4.2540 | 2.2463–5.5833 | 20/0/0 | secondary |
| Home | Lean | 57.680 (46.396–78.151) | 17.538 (13.220–28.583) | 3.4310 | 2.0067–4.1233 | 20/0/0 | secondary |

## Correctness and scope

All 800 measured launches produced the complete expected output bytes.

This comparison changes the executable, language runtime, file handling, scanner and serializer together. It does not isolate a single source of savings. The results describe a standalone heading index for this grammar, these files and this host. They say nothing directly about startup of Obsidian itself. See the [checks and reproduction steps](README.md).
