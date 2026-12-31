# One traversal for at most sixteen prices

Each arithmetic node returns a constant integer or a stream of exact
values. A constant pair costs one operation. For varying inputs, built-in
maps apply integer operators in order, repeating a constant when only
one side varies. The final sum consumes those streams.

Each condition compares integer scores directly. Swapping branches handles
complements. Shifting a strict cutoff by one includes equality. A uniform
decision visits one branch. A mixed decision sends each branch its original
indices, then advances the selected stream at each position.

The solver assumes valid trees and pure arithmetic. Large products still
require wide integers. Mixed conditions create temporary lists and iterators
whose setup may outweigh saved dispatch on tiny inputs.
