# Rolling wind summaries

A station logs east-west wind every second in centimetres per second.
Positive readings point east. The viewer requests each window's minimum,
maximum and sum to show extremes and calculate mean signed velocity.

Background wind varies linearly between random levels every five to twenty
minutes. Short fluctuations retain roughly three quarters of their previous
value. Each second has a one in 150 chance of starting a gradually decaying
gust.

Each request independently picks a uniform width between one eighth and
three quarters of the archive, rounding both bounds up, then a uniform
valid end position. Windows exclude their right endpoint. The model omits
gaps and sensor drift.
