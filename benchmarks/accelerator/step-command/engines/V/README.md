# Advancing a repeating schedule of integer updates

Each step maps a vector to a matrix product plus a constant column. Appending a fixed one to the vector makes this a linear map. The engine omits the implied bottom row and keeps separate input and output buffers so every assignment reads the previous state.

For short runs the engine performs at most 32 literal updates. Otherwise it multiplies each successive step on the left to form one period. Squaring doubles the number of periods represented. Applying the powers selected by the binary period count advances exactly that many periods. The remaining steps start at the beginning of the schedule.

The engine declines when a completed entry exceeds 4,096 magnitude bits. Each sum contains at most sixteen products and a constant. Allowing up to 8,197 temporary bits preserves cancellation. For d fields, p steps per period and q complete periods, powering uses O((p + log q)d³) integer operations and O(d²) working integers. No plan survives the call.
