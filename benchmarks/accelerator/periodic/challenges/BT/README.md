# The final step of the first period

Eight cases compare adjacent stopping points on the same inputs. A one-step
schedule distinguishes an empty prefix from a full update. A three-step
transfer reads the old pending amount twice while resetting it. Writing the
reset early corrupts both other fields.

Eight large shears and seven inverses leave just the first shear at tick 15.
Tick 16 undoes it and translates the original pair. Intermediate values exceed
100 bits, so rounding can spoil that cancellation. At tick 17 the first shear
acts on the translated pair. Running the prefix before the full period changes
the result.
