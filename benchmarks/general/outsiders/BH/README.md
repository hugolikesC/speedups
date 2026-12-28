# Mobile print desk calendars

This application uses the BH stock operation to forecast unfinished print
jobs. Each of three desks has independent queues for flyers, posters and
banners. A desk takes new bookings before processing the day's work.
Each lane can finish up to its scheduled capacity. Unused capacity expires.
The calendar starts on Monday. A second weekend shift doubles capacity on
Saturday and Sunday.

One stage represents a calendar day. An omitted desk keeps its waiting
list, including on a travel day. A handover transfers the old venue's
remaining work to a central shop and loads the new venue's opening queue.
Only the local queues appear in the forecast. Each edit returns the
closing counts for every desk after the whole revised calendar.

## Two editing sessions

Both start with a three-week calendar and make six further edits.

* **Ordinary** follows desks on different tours. The operator revises
  bookings, inserts a closure that shifts later work onto different
  weekdays, adds a final workday and cancels the earlier closure.
* **Adverse** keeps every desk at one long fair. The operator adjusts
  staffing for a single lane at a time in the last four days. No handover
  cuts off earlier dependencies, and very little of the calendar remains
  to replay after each change.

The stock operation's delivery field holds new bookings, and its sales
field holds service capacity. Tour lengths determine irregular handovers
and inactive days. The fair concentrates revisions near the end of the
calendar.

## Specialist and checks

The specialist retains the immutable closing queues for each day and
restarts at the first edited day. It updates three lanes with explicit
integer arithmetic and supports other widths with a loop. All reads use
the same opening snapshot, so simultaneous assignments and repeated
destinations preserve the operation's ordering rules.

After a splice, a closing snapshot on an unchanged day can end replay if
the queues match and the net change in calendar length is a multiple of
seven. Subsequent days then have identical inputs and weekday multipliers.
Other shifts replay through the end. Splicing moves list references,
and keeping all closing states costs storage proportional to calendar
length times the state size. An early edit can require a full replay.

Run `python3 -B check.py /path/to/trial.py` with the BH module. The checks
compare complete ordered snapshots and integer types on seeds 1 and 2,
including additional histories with changed weekdays, repeated writes,
cross-desk reads, handovers and an empty calendar.
