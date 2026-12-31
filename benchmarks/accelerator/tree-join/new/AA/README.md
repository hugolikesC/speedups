# Auditing temperature batches by stream

A gateway polls 8 to 32 thermometers in rotation. Each batch carries 8 to 24 readings, with the last batch cut to fit. Deviations drift by up to two tenths of a degree per reading. Each stream uses a shared factory calibration. About one quarter also have a trial profile.

For each batch, combine a reading with one calibration profile and reference point, then one reporting rule and destination. Group these combinations by stream. Trial profiles reverse the sign of the reading score. Rule polarity, severity and destination priority scale the score. Suppressed batches contribute zero weight while retaining their counts.

Each reading has at most two profiles with four points each and four rules with three destinations each. Small inputs reserve one record per key before adding options. This audit counts configured combinations. It does not apply calibration curves or decide whether thresholds trigger alerts.
