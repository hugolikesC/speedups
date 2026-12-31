# Exact counter controls at the signed limits

Six instances use all sixteen fields. Three share a horizon of 922,337,203,685,477 ticks. Indices below start at zero.

- **ringmaximum** subtracts 17i from slot i to expose a rotation with a uniform gain of 10,000 per tick. Slot 15 receives adjusted slot 4 and finishes at 2⁶³ − 1.
- **shearminimum** reduces the first counter by 20,000 every two steps. The final unmatched step subtracts 97 from that counter and puts −2⁶³ in slot 1.
- **onepastmaximum** gains 30,000 per three steps. Two remaining reflections add 14,000, giving exactly 2⁶³.

Two short cases check simultaneous reads. In **pipeline** three shifts leave −3, 1 and 4 at the front. Each surviving input gains six. In **reflection** the linear map is 125,000 times the all-ones matrix minus one million times the identity. Its square scales by 10¹². The two offsets combine to −999,999 times the original bias because its entries sum to zero. The third step resets everything, bounding all future periods.

Three longer cases exceed machine range.

- **ladder** repeatedly adds each preceding counter. Pascal's identity gives the binomial coefficient choosing i + 1 from the tick count in slot i.
- **depotcharges** bills arithmetic progressions of stock levels. The final depot receives one more update than charge.
- **redistribution** applies paired opposite transfers. The total starts at −8 and grows by 32 per step, so summing prior totals yields each quadratic adjustment.

The checker independently powers complete periods, bounds absolute intermediate sums and compares short prefixes with literal updates.
