# Release directory

This snapshot covers **60 releases and 355 attached files** through Speedups 0.44.0, Galaxy 2.3.0, StepFast 0.2.0, LoopRun 0.1.0, FirstStep 0.3.0 and Direct Launch 0.1.0. The attached files total 210,865,396 bytes. It includes every uploaded checksum list and excludes GitHub’s automatically generated source archives. A release link opens its notes and downloads. A source link opens the exact tagged revision.

Start with [Python 0.44.0](https://github.com/hugolikesC/speedups/releases/tag/v0.44.0), [Galaxy 2.3.0](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v2.3.0) or the [first-run guide](https://github.com/hugolikesC/speedups/blob/v0.44.0/docs/first-run.md). Compare results in the [research index](https://github.com/hugolikesC/speedups/blob/v0.44.0/benchmarks/accelerator/INDEX.md). See [all GitHub releases](https://github.com/hugolikesC/speedups/releases) for later additions.

## What to open first

| Goal | Entry point |
| --- | --- |
| Run a short command from Python on a Mac | [Direct Launch 0.1.0](https://github.com/hugolikesC/speedups/releases/tag/directlaunch-v0.1.0) |
| Run a byte scan, range loop or update rule from one command or Python module | [FirstStep 0.3.0](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.3.0) |
| Read a Python range loop from a command | [LoopRun 0.1.0](https://github.com/hugolikesC/speedups/releases/tag/looprun-v0.1.0) |
| Run integer loops from source | [StepFast 0.2.0 binaries and wheels](https://github.com/hugolikesC/speedups/releases/tag/stepfast-v0.2.0) |
| Explore the request mix | [Download the offline chart](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.3.0/First-answer-mix.html) |
| Check the first call on a short loop | [One count and a large price](https://github.com/hugolikesC/speedups/blob/v0.44.0/benchmarks/accelerator/ordinary-loops/single-count/RESULTS.md) |
| Evaluate a Python loop | [Start and length study](https://github.com/hugolikesC/speedups/tree/v0.44.0/benchmarks/accelerator/ordinary-loops/range-lengths) |
| See when the wrapper declines | [24 varied programs](https://github.com/hugolikesC/speedups/tree/v0.44.0/benchmarks/accelerator/ordinary-loops/plain-sums/transfer) |
| Combine several ready calculations | [Packet 1.3](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.3.0) |
| Search files with many terms | [Speedfind 1.1](https://github.com/hugolikesC/speedups/releases/tag/speedfind-v1.1.0) |
| Browse experiments and source notes | [Galaxy map and vault](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v2.3.0) |
| Check the earlier prototypes | [Source guide](https://github.com/hugolikesC/speedups/blob/v0.44.0/benchmarks/SOURCE-NOTES.md) |

## Check a download

The [file list](files.tsv) includes a source revision, size, SHA-256 and direct download address for every attachment. The [offline checker](check.py) uses Python 3.10 or later. Save both files together. The checker reads the listed files, compares sizes and checksums, and checks each release’s own `SHA256SUMS`. It does not install, extract or execute any downloaded program. Extra files are ignored.

For one release, download every attachment including `SHA256SUMS` into the same directory. For the full archive put each release in a folder named after its tag. For example, run these commands from the directory containing the checker and index.

~~~sh
python3 -IBS check.py ./v0.44.0 --tag v0.44.0
python3 -IBS check.py .
~~~

To check the files inside each Python wheel as well, run `python3 -IBS check.py . --wheel-records`. The checker verifies all outer files first. It then reads each wheel’s `RECORD` and checks the listed sizes and SHA-256 digests against the members in the archive. It excludes `RECORD` itself from the payload count. This snapshot passed that check for 200 wheels containing 15,703 payload records.

Every listed attachment was checked against the size and digest reported by GitHub. We also compared the files with the checksum list in each release and verified each source revision against the repository’s main branch. This checks the bytes in the snapshot. It makes no claim of independent signing or current performance for the earlier releases. The [checker tests](test_check.py) run on small temporary files.

## Python packages

| Release | Source | Files | Total bytes |
| --- | --- | ---: | ---: |
| [v0.44.0](https://github.com/hugolikesC/speedups/releases/tag/v0.44.0) | [6ae7822cad](https://github.com/hugolikesC/speedups/tree/6ae7822cadb2ffd6eda48afdb0f6934c003eb267) | 9 | 2,148,188 |
| [v0.43.0](https://github.com/hugolikesC/speedups/releases/tag/v0.43.0) | [03c6b5c749](https://github.com/hugolikesC/speedups/tree/03c6b5c74908ee2de1afade34fbdb9c73551895d) | 9 | 2,141,438 |
| [v0.42.0](https://github.com/hugolikesC/speedups/releases/tag/v0.42.0) | [77041813c4](https://github.com/hugolikesC/speedups/tree/77041813c46b7ceeede3dab51991a93e9d5f61cd) | 9 | 2,138,080 |
| [v0.41.0](https://github.com/hugolikesC/speedups/releases/tag/v0.41.0) | [7cf524a922](https://github.com/hugolikesC/speedups/tree/7cf524a92260e267204d63df5b2b50b3e4072e9e) | 9 | 2,133,366 |
| [v0.40.0](https://github.com/hugolikesC/speedups/releases/tag/v0.40.0) | [f740a97ecb](https://github.com/hugolikesC/speedups/tree/f740a97ecbd5f4c3efec2d6bcfd4e5dd5d9b081a) | 9 | 2,117,307 |
| [v0.39.0](https://github.com/hugolikesC/speedups/releases/tag/v0.39.0) | [4c2a5a3145](https://github.com/hugolikesC/speedups/tree/4c2a5a314527079e187ae3519a20d60af95efa73) | 9 | 2,107,973 |
| [v0.38.0](https://github.com/hugolikesC/speedups/releases/tag/v0.38.0) | [a74e5ef312](https://github.com/hugolikesC/speedups/tree/a74e5ef3121f02e88fffb61f2d08fad5738969d1) | 9 | 2,062,385 |
| [v0.37.0](https://github.com/hugolikesC/speedups/releases/tag/v0.37.0) | [c63f50ec97](https://github.com/hugolikesC/speedups/tree/c63f50ec97edf3161ada2dba00e5f92aed28fda8) | 9 | 2,049,020 |
| [v0.36.0](https://github.com/hugolikesC/speedups/releases/tag/v0.36.0) | [f7f7125a75](https://github.com/hugolikesC/speedups/tree/f7f7125a75c13f0c56f08f1a1c851422a7ef28ca) | 9 | 2,001,924 |
| [v0.35.0](https://github.com/hugolikesC/speedups/releases/tag/v0.35.0) | [8bee4ea505](https://github.com/hugolikesC/speedups/tree/8bee4ea5059fa8313fd482064ac32bf92ae781d9) | 9 | 1,982,360 |
| [v0.34.0](https://github.com/hugolikesC/speedups/releases/tag/v0.34.0) | [3617a70449](https://github.com/hugolikesC/speedups/tree/3617a70449dcf0868e5043d0a63a3b78ac865327) | 9 | 1,938,910 |
| [v0.33.0](https://github.com/hugolikesC/speedups/releases/tag/v0.33.0) | [f4bf6326bf](https://github.com/hugolikesC/speedups/tree/f4bf6326bfbddf558558df24905d7ed7d5526029) | 9 | 1,879,628 |
| [v0.32.0](https://github.com/hugolikesC/speedups/releases/tag/v0.32.0) | [d7fd667a80](https://github.com/hugolikesC/speedups/tree/d7fd667a8033e64ea70a0543aeea4cd4f27df43f) | 9 | 1,845,814 |
| [v0.31.0](https://github.com/hugolikesC/speedups/releases/tag/v0.31.0) | [958cbce300](https://github.com/hugolikesC/speedups/tree/958cbce30026e178c62e2d2dc05c3d2cfb640861) | 9 | 1,784,965 |
| [v0.30.0](https://github.com/hugolikesC/speedups/releases/tag/v0.30.0) | [dc17da12f7](https://github.com/hugolikesC/speedups/tree/dc17da12f7100ef78cf9b27b86e2352899133c11) | 9 | 1,747,130 |
| [v0.29.0](https://github.com/hugolikesC/speedups/releases/tag/v0.29.0) | [6bc76812de](https://github.com/hugolikesC/speedups/tree/6bc76812decde7b8aed736821eecf050d2f153eb) | 9 | 1,725,368 |
| [v0.28.0](https://github.com/hugolikesC/speedups/releases/tag/v0.28.0) | [cdfeb9f47e](https://github.com/hugolikesC/speedups/tree/cdfeb9f47e436c0b51c556b76bc3bbd15b2a363c) | 9 | 1,680,295 |
| [v0.27.0](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0) | [f550580c93](https://github.com/hugolikesC/speedups/tree/f550580c93e4c8b9b2e1e46db1f48e8867446491) | 9 | 1,615,511 |
| [v0.26.0](https://github.com/hugolikesC/speedups/releases/tag/v0.26.0) | [f7a30c644f](https://github.com/hugolikesC/speedups/tree/f7a30c644f1cc18b6f95456c4ef8192de51af426) | 9 | 1,594,607 |
| [v0.25.0](https://github.com/hugolikesC/speedups/releases/tag/v0.25.0) | [d91b249cee](https://github.com/hugolikesC/speedups/tree/d91b249cee028f8093a83f58e0a5f096fd9972ec) | 9 | 1,551,972 |
| [v0.24.0](https://github.com/hugolikesC/speedups/releases/tag/v0.24.0) | [0e67205033](https://github.com/hugolikesC/speedups/tree/0e672050334076ebb7bc30cc3c390bd451d9f935) | 9 | 1,524,294 |
| [v0.23.0](https://github.com/hugolikesC/speedups/releases/tag/v0.23.0) | [3090792dd7](https://github.com/hugolikesC/speedups/tree/3090792dd7fee08d8e7d49c169176ea9785bd187) | 11 | 1,667,706 |
| [v0.22.0](https://github.com/hugolikesC/speedups/releases/tag/v0.22.0) | [74d2e0f236](https://github.com/hugolikesC/speedups/tree/74d2e0f23604019b842bb91323c9ac7c5439cb54) | 11 | 1,588,007 |
| [v0.21.0](https://github.com/hugolikesC/speedups/releases/tag/v0.21.0) | [5a5bf886f4](https://github.com/hugolikesC/speedups/tree/5a5bf886f48ce8a939f7a36893399cff6f5f836a) | 16 | 1,861,165 |
| [v0.20.0](https://github.com/hugolikesC/speedups/releases/tag/v0.20.0) | [c6df6b581e](https://github.com/hugolikesC/speedups/tree/c6df6b581edf1bdd4b9f9fbedf5dd04d752cb649) | 11 | 1,512,904 |
| [v0.19.0](https://github.com/hugolikesC/speedups/releases/tag/v0.19.0) | [cf4c1469c5](https://github.com/hugolikesC/speedups/tree/cf4c1469c532f4f8c9d19a4b9643ad40b4b1e4a1) | 3 | 400,243 |
| [v0.18.0](https://github.com/hugolikesC/speedups/releases/tag/v0.18.0) | [b11d8c0e8f](https://github.com/hugolikesC/speedups/tree/b11d8c0e8f5b7b4a33c353fe66dd766720e8023a) | 2 | 151,137 |
| [v0.17.0](https://github.com/hugolikesC/speedups/releases/tag/v0.17.0) | [b5e23928ff](https://github.com/hugolikesC/speedups/tree/b5e23928ff8d1c303d693458f6fd5de4be789a89) | 2 | 115,508 |
| [v0.16.0](https://github.com/hugolikesC/speedups/releases/tag/v0.16.0) | [5b33905679](https://github.com/hugolikesC/speedups/tree/5b33905679d788483e90c11cb14e45f6034b2053) | 2 | 71,597 |
| [v0.15.0](https://github.com/hugolikesC/speedups/releases/tag/v0.15.0) | [51a5d02c6b](https://github.com/hugolikesC/speedups/tree/51a5d02c6bb867b3655003bfb4f1d9d31ea771c4) | 2 | 50,271 |

## Obsidian research vaults

| Release | Source | Files | Total bytes |
| --- | --- | ---: | ---: |
| [galaxy-v2.3.0](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v2.3.0) | [4ad4e99774](https://github.com/hugolikesC/speedups/tree/4ad4e99774faee0f51d6cfa3414dbeda3b13bb18) | 5 | 10,606,203 |
| [galaxy-v2.2.0](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v2.2.0) | [689f73260c](https://github.com/hugolikesC/speedups/tree/689f73260c010e2547f1cbb0ea92865be1279f3d) | 4 | 10,548,427 |
| [galaxy-v2.1.0](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v2.1.0) | [3fdd381ffa](https://github.com/hugolikesC/speedups/tree/3fdd381ffaf82611e2b7bcac2d4b8ab3fcad28b1) | 4 | 10,197,882 |
| [galaxy-v2.0.0](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v2.0.0) | [5947f37669](https://github.com/hugolikesC/speedups/tree/5947f3766965439ee37ea83b8db9f02c48c9b162) | 4 | 8,178,556 |
| [galaxy-v1.2.0](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.2.0) | [70346f0671](https://github.com/hugolikesC/speedups/tree/70346f067180ccc3b5d949eda5760b885fdd0e39) | 4 | 20,831,024 |
| [galaxy-v1.1.0](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.1.0) | [860d561f97](https://github.com/hugolikesC/speedups/tree/860d561f97219eac5aa84c4123c28537c5d8a3fe) | 4 | 20,635,950 |
| [galaxy-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.0.0) | [0e41239349](https://github.com/hugolikesC/speedups/tree/0e41239349c85232169d404edaf874414fdf6766) | 4 | 20,590,402 |

## Commands and specialist tools

| Release | Source | Files | Total bytes |
| --- | --- | ---: | ---: |
| [batch-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/batch-v1.0.0) | [32789a98e4](https://github.com/hugolikesC/speedups/tree/32789a98e4a1b5c2d5bef89ade0979ebcc01951a) | 2 | 341,912 |
| [curve-v1.1.0](https://github.com/hugolikesC/speedups/releases/tag/curve-v1.1.0) | [4db1cb7bce](https://github.com/hugolikesC/speedups/tree/4db1cb7bce1cb214f58e526943cb33fa580bed82) | 2 | 1,169,862 |
| [curve-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/curve-v1.0.0) | [63669287d1](https://github.com/hugolikesC/speedups/tree/63669287d1a76f66d1eab74ccda5dafe575fe9f4) | 2 | 1,147,632 |
| [directlaunch-v0.1.0](https://github.com/hugolikesC/speedups/releases/tag/directlaunch-v0.1.0) | [66a7f04e70](https://github.com/hugolikesC/speedups/tree/66a7f04e7028c7d93d770e28f0400d30255960a2) | 3 | 88,265 |
| [first-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/first-v1.0.0) | [49e4cae57f](https://github.com/hugolikesC/speedups/tree/49e4cae57fa4285a30fa3c539542f95a383452c1) | 2 | 1,237,967 |
| [firststep-v0.3.0](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.3.0) | [f99d14b9d5](https://github.com/hugolikesC/speedups/tree/f99d14b9d550b59e27c1a4778fc33862740557b3) | 6 | 10,012,175 |
| [firststep-v0.2.0](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.2.0) | [d825753bc0](https://github.com/hugolikesC/speedups/tree/d825753bc0f255263e23dd5a4e95b4c4f99e13af) | 6 | 9,548,429 |
| [firststep-v0.1.0](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.1.0) | [a0b2cbef9f](https://github.com/hugolikesC/speedups/tree/a0b2cbef9fd44d5552ff12f1de043530b578fb8a) | 6 | 13,786,536 |
| [headings-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/headings-v1.0.0) | [ebc9e2159f](https://github.com/hugolikesC/speedups/tree/ebc9e2159f8495e67862832e48e168e36470789f) | 7 | 313,664 |
| [join-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/join-v1.0.0) | [3b09cd3385](https://github.com/hugolikesC/speedups/tree/3b09cd3385233dbb5c2682fa7d5d32742273a6bb) | 2 | 276,535 |
| [looprun-v0.1.0](https://github.com/hugolikesC/speedups/releases/tag/looprun-v0.1.0) | [56c27d16e5](https://github.com/hugolikesC/speedups/tree/56c27d16e5b0ec2e0df1d048e183d14c94180b07) | 4 | 3,327,385 |
| [packet-v1.3.0](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.3.0) | [a0aee2152e](https://github.com/hugolikesC/speedups/tree/a0aee2152e7c31b5de17ed340a42dfbf179bab35) | 2 | 1,366,620 |
| [packet-v1.2.0](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.2.0) | [4cb7b0018b](https://github.com/hugolikesC/speedups/tree/4cb7b0018b20068ee33fb0e8f8b318244ca02bca) | 2 | 1,339,539 |
| [packet-v1.1.0](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.1.0) | [bedd4e113d](https://github.com/hugolikesC/speedups/tree/bedd4e113dd4ec043817dd3cb2f055e12f5b4485) | 2 | 1,291,040 |
| [packet-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.0.0) | [731c27fd0b](https://github.com/hugolikesC/speedups/tree/731c27fd0bdb7a7807077154494930562621652e) | 2 | 1,239,402 |
| [prefix-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/prefix-v1.0.0) | [85dda17b88](https://github.com/hugolikesC/speedups/tree/85dda17b886960de6e816f0f2a438b8874b79295) | 8 | 104,585 |
| [ranges-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/ranges-v1.0.0) | [c7c434bcc1](https://github.com/hugolikesC/speedups/tree/c7c434bcc1939fa74c4f4f4289b207dc3f846c96) | 2 | 883,996 |
| [sortfile-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/sortfile-v1.0.0) | [980507e567](https://github.com/hugolikesC/speedups/tree/980507e5678e42c20409ac2468a0bd70195f34e1) | 3 | 361,185 |
| [speedfind-v1.1.0](https://github.com/hugolikesC/speedups/releases/tag/speedfind-v1.1.0) | [4104359bc0](https://github.com/hugolikesC/speedups/tree/4104359bc0d89f25397595810688e0d01481f2e8) | 2 | 738,790 |
| [speedindex-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/speedindex-v1.0.0) | [f848f4b6c3](https://github.com/hugolikesC/speedups/tree/f848f4b6c38fad6000696847b451c3465ebe8ce6) | 2 | 840,772 |
| [step-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/step-v1.0.0) | [c7c434bcc1](https://github.com/hugolikesC/speedups/tree/c7c434bcc1939fa74c4f4f4289b207dc3f846c96) | 2 | 1,155,115 |
| [stepfast-v0.2.0](https://github.com/hugolikesC/speedups/releases/tag/stepfast-v0.2.0) | [09ee557195](https://github.com/hugolikesC/speedups/tree/09ee557195e914de17dd178f042a6c6f881f1e1a) | 6 | 10,359,766 |
| [sum-v1.0.0](https://github.com/hugolikesC/speedups/releases/tag/sum-v1.0.0) | [6f2bf13869](https://github.com/hugolikesC/speedups/tree/6f2bf13869e4c5c3a5eb5a228a5055bebcbc199c) | 2 | 1,156,707 |
