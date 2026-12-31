# Resort day-pass availability

A resort tracks day-pass inquiries and withdrawals. Each event identifies a resort and date. Guests favor the last two days of each calendar block. A withdrawal reverses one earlier inquiry for that date.

Each event joins to activities offered that day. Each activity links independently to service options and scheduled starts. Each start links to stations with zero to two vacant places. Midday sessions tend to have fewer vacancies.

The count per resort includes one combination per event, activity, option, start and station, even for withdrawn inquiries and closed sessions. The weighted total counts vacant places across open choices for outstanding inquiries. Withdrawals subtract the original contribution using the same availability snapshot.

At most four activities, three options, four starts and two stations give 96 combinations per event. All options fit every start of the activity. Several guests can see the same vacancy, so the total can exceed physical capacity.
