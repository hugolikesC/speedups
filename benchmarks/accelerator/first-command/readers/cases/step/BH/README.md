# Reading distribution center schedules

The shortest record describes a pallet pickup. A cross-dock export uses spaces, tabs and both line endings. It spells zero with a minus sign in the state, a matrix and the tick count. Four depot balances track grams against a plan. Their transfer records reach both signed limits and the maximum tick count.

A conveyor export uses sixteen fields and sixteen scheduled waves. Space padding and a final carriage return and newline fill a 128 KiB record. One extra newline exceeds the byte limit. Another export exceeds the negative transfer limit by one gram. Both remain valid JSON.

The standard decoder rejects a pickup count with a leading zero and a missing final bracket. Separate checks compare all nested values and enforce dimensions and bounds without applying any updates.
