# Whitespace at batch boundaries

The two mixed streams vary spaces inside expressions and place horizontal tabs between JSON tokens. One uses CRLF throughout. The other ends without a newline. A third alternates a stationary state and an empty walk result across all 128 lines. The wide stream puts 8192 bytes of whitespace between fields and uses a JSON escape for an ordinary space inside a sum.

Whitespace inside a required empty string makes it nonempty. A second JSON value after a tab also invalidates its line. Both faults follow two valid commands, so any partial output is wrong. The remaining failures split a signed number or supply negative ticks.

The checker compares syntax trees, works through short transitions and uses exact arithmetic for the long series, constant increments and single-state walk. Valid output always ends with LF.
