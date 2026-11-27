# Harmony4D CoTracker3 diagnostics

Signal = median |ray residual| on GT joints with camera b one frame late. Noise = median |ray residual| of CoTracker3 tracks at the true offset. Visible = fraction of joint observations CoTracker3 marks visible in both views.

| pair | axis angle | signal (px) | noise (px) | noise / signal | visible |
|---|---|---|---|---|---|
| 01_hugging cam03-cam05 | 12° | 1.1 | 4.2 | 3.73 | 28 % |
| 01_hugging cam01-cam08 | 84° | 1.0 | 8.4 | 8.58 | 22 % |
| 01_hugging cam03-cam20 | 111° | 1.2 | 3.3 | 2.76 | 18 % |
| 01_hugging cam07-cam17 | 148° | 1.5 | 12.1 | 8.33 | 22 % |
| 06_sword3 cam15-cam18 | 41° | 2.5 | 1.5 | 0.59 | 16 % |
| 06_sword3 cam14-cam18 | 74° | 2.8 | 2.8 | 1.00 | 8 % |
| 06_sword3 cam14-cam19 | 104° | 2.7 | 1.9 | 0.72 | 6 % |
| 06_sword3 cam02-cam12 | 165° | 3.3 | 3.2 | 0.97 | 9 % |
| 08_ballroom2 cam10-cam19 | 41° | 0.8 | 1.6 | 2.02 | 5 % |
| 08_ballroom2 cam13-cam17 | 51° | 1.0 | 3.8 | 3.76 | 9 % |
| 08_ballroom2 cam02-cam16 | 111° | 0.8 | 2.4 | 3.03 | 3 % |
| 08_ballroom2 cam07-cam17 | 167° | 1.2 | 2.4 | 1.93 | 3 % |
