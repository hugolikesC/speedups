# Which side of the boundary?

Read each comparison with the parent on the left. If the parent is strictly smaller, search the sorted child keys after the last tie. Including ties moves the boundary to the first equal key. A greater parent instead needs the lower part of the child list.

With a parent key of zero, two positive child keys contribute seven. Including two rows tied at zero raises the count to four and the total to fifteen.

Other cases test opposite comparisons on siblings, different columns along a chain, and a group whose matching rows contribute zero. The checker enumerates every combination and confirms that reversing any ordered comparison or changing its strictness alters the expected output.
