"""Empty inputs at the root, inside a join tree and among its leaves."""


def cases():
    one = ((1, 0, 0, 0),)
    pair = one * 2
    roots = ((2, 0, -(2**31), 0),) * 2 + ((-1, 0, 2**31 - 1, 0),)

    yield "lone_empty", ((),), (), 1
    fork = ((0, 1, 2), (0, 2, 3), (1, 3, 1))
    yield "empty_root_with_descendants", ((), pair, pair, pair), fork, 3

    # The same four factors arrive in opposite orders on one parent key.
    star = ((0, 3, 1),) * 4
    factors = ((), pair, ((-1, 0, 0, 0),), pair)
    yield "empty_first_sibling", (roots,) + factors, star, 2
    yield "empty_last_sibling", (roots,) + factors[::-1], star, 2

    chain = tuple((i, 1 + i % 3, 3 - i % 3) for i in range(11))
    split = (roots,) + (pair,) * 5 + ((),) + (pair,) * 5
    yield "empty_chain_interior", split, chain, 2

    # Tables 0, 1, 4, 6 and 11 form a path with seven side branches.
    parents = (0, 0, 1, 1, 4, 4, 6, 6, 4, 0, 6)
    tree = tuple((parent, 1, 1 + i % 3) for i, parent in enumerate(parents))
    spine = (roots, pair, (), (), pair, (), pair, (), (), (), (), one)
    yield "empty_side_branches", spine, tree, 2

    prefix = (roots,) + (pair,) * 10
    yield "empty_final_leaf", prefix + ((),), tree, 2
    yield "zero_weight_final_leaf", prefix + (((0, 0, 0, 0),),), tree, 2
