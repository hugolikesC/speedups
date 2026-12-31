# Tracking fabric feed through a stitch programme

A sewing machine reinforces a seam along a strip of fabric. Each instruction moves the feed by a signed number of tenths of a millimetre, then jumps to the next stitch address. A request gives a saved address and a stitch count. Its answer gives the next instruction and the net distance advanced. Reverse stitches subtract from that distance.

The controller stores three instructions together for each interval. It stitches a short section forward, retraces the same intervals in reverse order, then stitches forward again. Sections form a repeating band. Some tapes begin with a single pass over a leader strip. Requests mix new starts, section starts and mid-pass resumptions.

The synthetic model ignores slipping, transverse motion and thread consumption. Run `python3 -IBS -bb check.py` for short simulations and a generation check at the largest horizon.
