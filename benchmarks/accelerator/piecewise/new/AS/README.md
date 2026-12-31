# Handling charges for a returns manifest

A retailer sends a batch of returned parcels to a processing service.
The service charges once to open a nonempty manifest. Each parcel incurs
a handling fee. A prepaid allowance gives the first few parcels a credit
against that fee. All amounts are integer millionths of a dollar.

To avoid duplicate handling claims, the service compares each new entry
with every earlier entry. Entry x, numbered from zero, needs x comparisons.
The cumulative count through that entry is x(x + 1)/2. If this count
exceeds the contracted allowance, every comparison for that entry uses
the higher rate. An exact fit still receives the standard rate.

The seed selects prices and allowances for the announced batch size.
The total excludes refunds, shipping and any corrections after review.
Very large batches exercise the arithmetic of the quote without modeling
the feasibility of carrying out all those comparisons.
