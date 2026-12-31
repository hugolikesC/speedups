# Advancing a two-colour granule blending line

Each four-tick cycle leaves the light hopper preloaded and the dark hopper empty. The first cycle also transfers any extra opening stock. It bags the initial mixer and receiver contents. Every subsequent cycle bags the preceding mix, leaving the newest batch in the mixer.

The specialist multiplies steady increments by the cycle count and adjusts for opening stock. Extra light contributes to three waiting measurements and extra dark to four. It then applies up to three remaining steps. Work and storage are constant.

The signed arithmetic relies on the generator. Steady light and dark doses reach 10,718 and 1,530 grams. Waiting per cycle equals the preload plus twice the light dose and three times the dark dose, less both trims and twice the finish. That gives at most 25,932 gram-ticks plus a one-time correction of 153. Across 250 trillion cycles all counters fit signed 64-bit integers. Each output gets a separate big.Int. Different calibrations require new bounds.
