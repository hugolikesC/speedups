# Timing a cut between two cameras

An editor has n frame boundaries from two synchronized cameras. Choose a start, cut and finish in strictly increasing order. The first shot plays normally. For the second shot, each source frame lasts one to three output frames. The editor specifies how many frames longer the second shot should run. A negative target asks for a shorter shot.

The query sums squared deviations from that target across every possible edit. For example, a four-frame first shot and a three-frame second shot played at half speed differ by two output frames. A target of three contributes one squared frame.

The specialist counts ways to mark one or two frames within the shots. These counts give the linear and quadratic terms with a fixed number of integer operations. It assumes constant playback rates and excludes transitions and audio. Run `python3 -IBS -bb check.py` to verify both implementations.
