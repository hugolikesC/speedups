# Budgeting idle lighting at ticket kiosks

A kiosk dims its screen after a sale while a rim light pulses around the controls. Each quarter-second tick charges the current lights against a fixed energy budget. A request returns the final lighting state and cumulative difference in millijoules. Negative totals mean energy saved.

Each equipment profile has a table of screen levels and pulse phases. A bright rim lowers the requested screen setting. The driver changes brightness by a limited number of levels per tick. Different settings therefore converge while the pulse continues. A short final table may represent a rim with no adjustable screen.

Requests start after transactions, during idle operation or from saved settings. The model treats energy per screen level as constant and excludes other electronics. No new sales interrupt a replay. Long durations test the arithmetic beyond a realistic idle period.
