# Checking scalar prices before choosing a branch

Each example changes one part of a valid tariff. Nine booth prices rise from 7 to 23 in steps of two, totaling 135. The reserve price never applies. Eight trips carry one through eight units respectively. The first and last cost 2 per unit and the others cost 5, totaling 153. The exception polynomial stays positive.

* `price_attribute` reads an integer attribute.
* `reserve_index` subscripts the reserve price.
* `reserve_list` constructs a list.
* `reserve_argument` supplies a tuple parameter.
* `extra_tuple` constructs a singleton tuple.
* `extra_set` constructs a set.
* `extra_dict` constructs a dictionary.
* `extra_argument` supplies a list parameter.

The corrections use scalar names and integer inputs. Checking only the chosen branch would miss seven violations. The remaining attribute lookup even returns the original price.
