# Cable car power on a shared meter

Two cable car lines draw from the same supply. The operator counts ticks at each net power level in kilowatts. Positive readings mean consumption and negative readings mean export. A zero reading can indicate idle equipment or balanced flows.

Each line moves paired cabins in opposite directions. Passenger traffic favors uphill travel early and downhill travel later. Each journey has three consecutive intervals. Acceleration adds a short surge to cruising demand. Braking offsets demand by three quarters of that surge, rounded down to whole kilowatts, for the same duration. Turnaround times vary independently between lines. Up to two additional records cover station duties around opening and closing.

The generator rounds second boundaries down to whole ticks. Short phases may vanish at coarse resolutions. This synthetic model omits storage and export limits. The direct histogram scans every tick and suits small horizons only.
