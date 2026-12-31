# Mailroom totals from arrivals and waiting trays

The five steps run Monday through Friday. The six state fields count internal letters and their pages, registered packets and their contents in pages, then cumulative pieces and pages dispatched. Internal mail leaves every morning. Registered packets leave on Tuesdays and Fridays. Both collections precede new arrivals.

Charge each packet one routing sheet as soon as it enters the calculation. Dispatched pieces plus waiting pieces then increase by the arriving pieces. Dispatched pages plus waiting pages and reserved sheets increase by the arriving pages and sheets. These identities hold for signed integers too.

Zero days preserves the input. Monday alone leaves the opening registered tray untouched by collection. By Tuesday every opening item has left. Multiply the weekly arrivals by the number of complete weeks, then correct for the final weekday. Friday leaves its own arrivals. Monday carries Friday's packets forward. From Tuesday through Thursday, only packets received since Tuesday morning remain.

The specialist uses a constant number of integer operations and slots. Integer costs grow with magnitude. Changing the pickup days requires new formulas.
