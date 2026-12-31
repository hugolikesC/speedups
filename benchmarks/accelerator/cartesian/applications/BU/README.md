# Energy across stage lighting fades

Choose opening and closing presets and one fixture package for each of four banks. Presets store front, side, back and spot levels as percentages. Scene styles couple those levels. Each package specifies a fixture count and three watt coefficients. At fractional level x, one fixture draws idle power plus a linear term in x and a quadratic term in x squared. The coefficients preserve rated power at full output.

Levels change linearly over three seconds. For endpoints a and b the mean squared level is (a² + ab + b²) / 3. Integrating power gives exact microjoules. The sum covers all alternatives, counting repeated presets separately. Dividing by the combination count gives mean energy per transition. The model omits external controls, dimmer quantization and shared equipment constraints.
