# Distinct words with shared ends

A batch can contain very few repeated words even when almost every pattern shares the same first or last bytes. Grouping by those bytes leaves many candidates. Each match still needs the correct discriminator and must fit entirely inside its request window.

In the dense prefix case, 240 words start with 63 zero bytes. The first two records create a run of 127 zeros. A 64-byte zero word matches at 64 overlapping starts. Another 63 words match once each and 176 are absent.

Four pairs reverse the text, patterns and windows together, preserving every count. Smaller cases isolate one-byte shifts, empty windows and nested matches. The shared guards case puts all distinguishing information in two interior bytes.
