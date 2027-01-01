# When eight steps cost less than deciding

Imagine a warehouse that numbers its shelves from ten billion. A clerk asks for the charges on the first eight shelves. The big number is an address. Subtract it from the stop and the job takes eight steps.

The [0.43 engine](../range-lengths/RESULTS.md) can replace certain long loops with a short calculation. It also knows to leave a tiny loop alone. Finding out which kind of loop it has been given can cost more than running the loop. This is especially awkward on a first call, when the program has no saved information about the function.

The cheap check in 0.43 looks at the spread of integers in the arguments and constants. A large spread sends the job to the source reader. That makes sense if one number is the number of repetitions, but a distant starting address or a large price can send the same signal. Reading the file, finding the right function and preparing its calculation can take hundreds of microseconds. The answer may take just one.

## Count the steps

A [prototype](early.py) looks at how this Python interpreter loads arguments for a range. Where it recognises the pattern, it can subtract endpoints or read the length directly. It uses the step too. A stride of three needs four visits to cover a distance of ten. Negative strides work the same way in the other direction.

With two loops it checks both the product and the length of the outer loop. A million empty rows still take a million trips through the outer loop. At most 384 visits and at most 384 rows qualify for the early return. That decision runs the function supplied by the caller. Only the existing planner can decide to replace its work with arithmetic.

We tried [24 programs using a length](../range-lengths/applications) and [24 using endpoints](../plain-sums/applications). We moved the second set ten billion places without changing the distances. These were familiar examples used to design the check. The [timings](TABLES.md) cover two input seeds on two versions of Python on one Mac. Every call started with a fresh engine and no saved plan.

For eight distant steps, 0.43 took 247 to 265 microseconds per program on average. The trial took about six. All 96 comparisons favoured the trial. The ratio of totals ranged from 41.3 to 42.3. Yet direct Python took only 1.3 to 1.6 microseconds. If the caller knows the job is tiny, just running it still wins.

Near zero the total also improved, but the trial won only 28 of 96 comparisons. A few expensive decisions swamped many small losses. Even the way the interpreter stores integer literals affected which calls the existing engine could dismiss quickly.

At size 384, each line qualified. A rectangular job rounded up to 19 rows of 21 cells, or 399 visits. We counted those extra cells before judging the choice of method.

## A wider test

Starting a new interpreter changed the picture again. For eight steps described by a starting point and a length, the ratio of 0.43 to the trial stayed between 0.996 and 1.037 from launch to exit. Reading inputs and loading Python cost tens of milliseconds. Saving microseconds inside the wrapper barely moved the clock.

Then we tried [192 other programs](WIDER.md), keeping the check unchanged. On small inputs 0.43 would try to plan 45 to 48 of them. The trial saved just one or two trips to the planner per pass. The total improved by less than 3%. At size 4,096 it kept all 133 arithmetic shortcuts and added about 1% to the time. The check failed the [rule for considering a default](WIDER-PLAN.md).

One clue came from [the misses](MISSES.md). Around 65% of the old engine's small-call time went to programs with one range taking a single name. That is a different question from finding the distance between two shelves. It asks which argument says how many times to run. Our next experiment can test that question without charging every already cheap call for the answer.

[Methods and checks](RESULTS.md) · [Recorded observations](measurements)
