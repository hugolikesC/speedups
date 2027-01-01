# Replay earlier decisions

The dispatcher in [loops.py](loops.py) is the file from [0.43.0](https://github.com/hugolikesC/speedups/blob/03c6b5c74908ee2de1afade34fbdb9c73551895d/speedups/loops.py). Several studies recorded a hash of that file. The [replay helper](replay.py) uses it for verification in a temporary source tree when the working version differs. It checks the archived file before handing it to the original audit. The working package and saved measurements are left alone.

For the single-count comparison the helper checks both the initial implementation and the correction. It presents each set under the paths that existed during recording. The original audit reads the original log hashes, then the same audit checks the second set against the corrected manifest. An additional test reproduces the original disabled-marker failure and verifies the correction. No new timing is needed.

From the repository root, for example, run

~~~sh
python3 -IBS -bb benchmarks/accelerator/ordinary-loops/single-count/audit.py verify
~~~

To collect fresh observations for an older study, use its source revision and a new destination. The replay helper runs on the verify command only. The installed library does not include this study folder.
