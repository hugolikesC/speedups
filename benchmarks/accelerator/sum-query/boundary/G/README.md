# Pricing book club allocations across branches

A rental network wants the cost of every possible outside allocation for its book clubs. Home branches handle local stock separately. Each request lists a home branch, reader count, spare copies and weeks on loan. Each offer lists the supplying branch, round-trip shipping, handling per copy and weekly rent per copy. All prices are in cents.

An eligible pairing pays shipping once. Spares incur the same handling and rent as readers’ copies. The total adds competing quotes, so it describes the option pool before anyone selects a supplier.

The synthetic network has one central branch and seven satellites. The central branch supplies a larger share of listings than requests. Equal prices can describe separate listings. Every offer can fill any request. The model excludes simultaneous capacity constraints and discounts.

Run `python3 -IBS -bb check.py` to verify the data and totals.
