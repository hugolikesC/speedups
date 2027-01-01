# When the stop is a sum

A programmer needs the total memory for a stack of square images. Each side is one pixel longer than the previous one. The program knows the size of the first image and the number of images. It can add the squares of the side lengths in a loop. To say where the loop ends, it adds the count to the first length.

That small addition made the difference between getting an immediate answer and actually visiting every image. Version 0.42 could handle a range from a starting position to a supplied stop. Give it the same loop with the stop written as the start plus a count, and it would run the loop. This is easy to miss in an experiment where the person generating the input conveniently works out both endpoints in advance.

We found the gap in an experiment that appeared to offer nothing to accelerate. Contributors had solved 24 problems using the algorithms they preferred. The image program already used a difference of two sums of squares. It was fast. But its author also supplied a little loop to check the answer. That loop gave us a useful example of how someone might actually write a calculation before finding the formula.

Four other checking functions used the same pattern. One cubed signed timing errors. One counted ordered selections of players. One totalled squared layer thicknesses. Another summed products of row and column addresses across a rectangle. Together these five examples led to a change in the way we read ranges. The previous engine recognised two of the 24 checking functions. The new one recognises seven. The main programs still get no shortcut.

There is a reason to keep the rule narrow. Suppose the first position is ten, the span is twelve and the step is three. The loop visits ten, thirteen, sixteen and nineteen. It has four visits, even though the span is twelve. With a negative step it may have none. A step of zero raises an error. The engine needs to preserve all of that behaviour.

It checks that the start appears again in the stop expression. An unrelated variable that happens to contain the same value today does not qualify. Once the arguments are known to be plain integers, the planner can calculate the endpoint and ask Python for the length of the resulting range. The distance between the two ends is the magnitude of the span. With a nonzero integer step the number of visits can never exceed that distance. This keeps the early check for short loops valid.

We fixed the proposed change and the questions before asking for 24 more examples. Sixteen visit a line and eight visit a rectangle. Some go backwards. At size 200,000 all 24 used exact arithmetic in place of the loop. Eight used the earlier one-dimensional calculation, three used the grid method and thirteen used power sums.

On one Apple Silicon Mac, with imports ready, the ordinary loops took 49.52 to 54.72 times as long as a first call to the new engine. A fresh process with prepared bytecode reduced that to 1.19 to 1.24 times. With an empty bytecode directory the difference from plain Python was within three percent either way. At size eight the new version actually cost more than the previous one. The ordinary function answered in about one microsecond. The specialist formulas were fastest in aggregate.

At a trillion positions plus seventeen, we compared only calculations that could finish without walking through the input. The engine and the application formulas agreed. The engine averaged 258 to 277 microseconds across the programs. There is no measured time here for a trillion visits. Reporting the visit count as a speed ratio would give a false impression of what was tested.

The point for someone choosing a tool is simple. If your program already knows a short formula, time it directly. If it still has a long loop, the engine now understands a common way to describe where that loop ends. Check a small answer first, and make sure the intended arguments still select a shortcut before asking for a very large one.
