# Advancing alternating wheel counters

Each sample counts pulses on the drive axle and idler of a model train. The drive adds its current increment before exchanging it with the alternate. Two samples therefore add both increments exactly once and restore their order. For t samples, multiply their sum by the number of complete pairs. An odd sample adds the original first increment and leaves the two increments exchanged. The idler adds its fixed increment t times.

After any positive duration, the displays depend only on the final counts. Position is 250 micrometres per idler pulse. Error is 200 times the drive count minus position. Zero samples preserve both incoming displays even when they disagree with the counters.

The shortcut uses a constant number of exact integer operations and temporary values. Integer widths grow logarithmically with duration for bounded inputs. The formula assumes fixed calibration, alternating drive increments and no counter wraparound.

The checker compares short runs directly. It reconstructs the linear map from individual basis steps and composes it independently through a quadrillion samples.
