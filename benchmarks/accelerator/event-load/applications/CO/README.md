# Escalator lighting across station shifts

A transit operator counts the quarter-hours spent at each combined lighting load in watts. The calendar begins at 6 am on Monday. A shift includes its start and excludes its end. Hours with every circuit off appear at zero watts.

Each seeded roster covers one to seven consecutive days for a bank of two to six escalators. Step strips and landing lamps switch on together. Landing lamps stay on for cleaning. Weekday rush periods add light twice a day, while weekends have one longer busy period. At stations with skylights a negative adjustment halves landing power around midday.

The generator samples rosters in dispatch order, clips shifts to the calendar and stops at the requested entry count. Work grows with that count. The direct check uses a difference array and counts running loads, so it needs a short calendar. Wattages and traffic patterns are synthetic. The model excludes motor consumption.
