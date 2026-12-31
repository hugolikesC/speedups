# Shipping mass for bookshop gift baskets

A bookshop wants the total shipping mass in milligrams for one of every feasible gift combination. Each combines a book, a basket and a pack of notepads. Distinct catalogue entries count separately even when their measurements agree.

Books list thickness in millimetres, leaf count, milligrams per leaf and binding weight in grams. Baskets list compartment depth and pocket width in millimetres, empty weight in grams and milligrams of filler per millimetre of unused depth. Each book needs at least one millimetre of filler. Packs list wrapped width in millimetres, pad count, grams per pad and band weight in grams. An exact pocket fit is allowed.

The model assumes standard book footprints and ignores stock limits. Run `python3 -IBS -bb check.py` for small examples. Large catalogues can produce cubically many combinations.
