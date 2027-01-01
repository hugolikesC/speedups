# One extension and the first answer in a running process

## Question

Can a single import handle a new integer loop or byte scan quickly enough to pay for loading, parsing and any compilation on the first call? Compare against ready Python functions, including a separately written control. Retain complete process times separately. Do not pool results from the two systems.

## Programs

The [published extension](https://github.com/hugolikesC/speedups/commit/c8c35227) accepts three forms of trusted input. Use all ten earlier F step rules, twelve H range functions and twelve J byte functions as development panels. A contributor prepared six new integer loops (K1 to K6) and six new byte scans (K7 to K12). The SHA-256 of the K file checksum list is `e595d8e2b1c1d7a861e4317bb84294340db4d22aa3296cf12f24490fa5408d30`. We will publish the protocol, sources, control code and schedule before inspecting K. Include every new file. A refused job counts as a loss. Stop at any wrong result, preserve the original attempt and explain any repair.

## Protocol

Test 64 and 1,000,000 iterations or bytes on all 46 programs. Also test 4,000,000 on all twelve K programs. Use seeds 34,155,921 and 60,714,929 plus the zero-based program index in F, H, J, K numeric order. A fresh uniformly generated file of each length is shared by all byte programs within a pass. A program sees no previously translated version of its source. Order the jobs and three blocks of six methods by fixed random shuffles and reverse the order within jobs and across jobs on pass two.

- **First use** starts with inputs and source bytes in memory. Time the extension import, the first call and creation of the return value. Use an installed module directory already on the import path. There is no prior import. For the two pure Python methods, start with the functions ready, and time just the computation. Include the initial state computation in the F controls. Select the faster Python median for each program and clock.
- **After import** uses the same first call with only the import time removed. Never use a second call to represent a first call. The engine retains no compiled program or previous result.
- **Whole command** includes process startup, input reading, execution, output collection and exit. Compare the same three methods with the corresponding standalone command (StepFast, LoopRun or ByteStep) and prebuilt checked and unchecked C programs specific to the file. Check the C result with signed overflow detection before timing unchecked C. Neither type of prebuilt C receives a fresh compilation charge. Operating system caches can be warm. Installation of all generic tools is excluded.

Verify answers with both trusted Python solutions. Confirm work counts and route selection in a separate diagnostic call. The three Python methods print durations in addition to their answers. Keep all samples including losses.

## Decisions

For the main test at one million units in K, each of the twelve programs contributes one median to each total. Require the better ready Python total to exceed the first use including import by a factor above two on both passes, with nine or more individual wins twice and at least four repeated wins in each family. For a broad tenfold result require a factor above ten twice and eight individual tenfold results twice, with at least four such wins per family. Show each family separately, including the worst loss. Four million and 64 are secondary comparisons using the same criteria. Give F, H and J separate rows. Report first use, after import and whole command separately.
