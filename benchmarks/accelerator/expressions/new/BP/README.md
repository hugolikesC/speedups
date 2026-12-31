# Battery reserves for field recorders

A field team reviews its stock of removable battery packs before sending recorders to remote sites. A candidate assignment uses one pack, a recorder with a matching connector and a deployment ending strictly before the pack’s service day. Identical inventory records represent separate units.

Each pack lists measured capacity in watt-hours and current charge as a percentage. Each deployment sets a minimum reserve percentage and daily recording and transmission minutes. The recorder idles for the remaining minutes. Mode power in milliwatts multiplied by elapsed seconds gives millijoules.

Each connector family receives a count of compatible assignments and the total energy left above reserve. Negative balances remain visible in the sum. A positive total can mask individual shortfalls. The model assumes a common departure date, constant power within each mode and no recharging. It evaluates alternatives independently and does not allocate units across simultaneous deployments.
