# Ink for a stencil calibration series

A print shop varies rectangular aperture width, height and wet ink thickness. The shop prints one sample for every combination using fewer than n adjustment steps in total. Width and height share a step size. All dimensions are in micrometres, so each cubic micrometre of deposited ink counts as one femtolitre.

The loops divide each step total between the aperture and the film, then split the aperture steps between width and height. Expanding the volume gives products of up to three distinct step counts. Summing a product of k counts gives C(n+2, 3+k). Mark one step in each selected count. Each mark consumes one step and splits a count into two parts. For n greater than k, this leaves n−1−k steps to distribute among 3+k parts and one allowance for unused steps. Otherwise the sum is zero.

The model excludes spreading and ink left on the stencil. Large inputs test arithmetic only.
