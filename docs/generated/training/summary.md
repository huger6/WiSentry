# Training run comparison

Threshold: how each run chose it (target validation recall, or fixed), and the final model's value. Time stretch: the training augmentation range (±), networks only. Mining: epochs between hard-negative mining passes, and whether they scored every training capture (all) or only those without a fall (no falls); networks only. EMA: horizon in epochs of the weight moving average that is validated and kept; networks only. Before (s): how long before a fall's impact peak an alarm still detects it; runs with 1.5 also ignore the windows that end in that span. Runs with different values are not comparable. Seed spread: how much models of the same fold disagree (standard deviation across seeds of fall recall / false alarms per hour, mean over folds). A run trained with `--distill` has a second row, *(distilled)*, with its students: one network each, trained to imitate the fold's seed models; its final model is a student.

| Run | Model | Split | Rooms | Band | Window (s) | Time stretch | Mining | EMA | Before (s) | Threshold | Fall recall | FA/h | Window AP | Seed spread | Latency (s) | Params | MACs/window |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `20261122_175508_baseline_capture_6957fa` | baseline | capture | all | movement | 4.0 | - | - | - | 0.5 | recall 0.95 (0.512) | 0.646 | 140 | 0.306 | - | 2.48 | - | - |
| `20261122_191737_cnn_gru_capture_6957fa` | cnn_gru | capture | all | movement | 4.0 | 0 | off | off | 0.5 | recall 0.95 (0.0433) | 0.552 | 153 | 0.221 | 0.075 / 65 | 2.46 | 21601 | 2733552 |
| `20261127_163729_cnn_gru_capture_935aad` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0 | off | off | 0.5 | recall 0.95 (0.0968) | 0.506 | 126 | 0.0992 | 0.11 / 51 | 1.48 | 21601 | 2733552 |
| `20261127_180919_cnn_gru_room_a7510d` | cnn_gru | room | sala_hugo, academy_3 | movement | 4.0 | 0 | off | off | 0.5 | recall 0.95 (0.0368) | 0.18 | 102 | 0.0258 | 0.039 / 27 | 2.59 | 21601 | 2733552 |
| `20261127_193307_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0 | off | off | 0.5 | recall 0.95 (0.0422) | 0.472 | 166 | 0.242 | 0.082 / 59 | 1.65 | 21601 | 2733552 |
| `20261127_194013_cnn_gru_capture_2651c9` | cnn_gru | capture | academy_3 | movement | 4.0 | 0 | off | off | 0.5 | recall 0.95 (0.924) | 0.597 | 107 | 0.533 | 0.084 / 63 | 2.01 | 21601 | 2733552 |
| `20261127_194504_baseline_capture_6957fa` | baseline | capture | all | movement | 4.0 | - | - | - | 0.5 | recall 0.95 (0.302) | 0.602 | 64.5 | 0.247 | - | 2.4 | - | - |
| `20261127_214816_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.1 | off | off | 0.5 | fixed 0.7 (0.7) | 0.51 | 41.6 | 0.364 | 0.081 / 29 | 1.75 | 21601 | 2733552 |
| `20261127_220536_cnn_gru_capture_9d96e0` | cnn_gru | capture | sala_hugo, academy_3 | wideband | 4.0 | 0 | off | off | 0.5 | fixed 0.7 (0.7) | 0.28 | 27.2 | 0.206 | 0.089 / 18 | 1.49 | 21601 | 2733552 |
| `20261127_222835_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.531 | 21.9 | 0.357 | 0.092 / 9.2 | 2 | 21601 | 2733552 |
| `20261127_223734_cnn_gru_room_6957fa` | cnn_gru | room | all | movement | 4.0 | 0.1 | off | off | 0.5 | fixed 0.8 (0.8) | 0.0737 | 49.8 | 0.0256 | 0.043 / 9.7 | 2.91 | 21601 | 2733552 |
| `20261127_224504_cnn_gru_capture_2651c9` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.1 | off | off | 0.5 | fixed 0.8 (0.8) | 0.572 | 22 | 0.576 | 0.11 / 13 | 1.59 | 21601 | 2733552 |
| `20261128_005546_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.572 | 27.4 | 0.36 | 0.087 / 17 | 1.86 | 21601 | 2733552 |
| `20261128_155916_cnn_gru_capture_935aad` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.639 | 29.8 | 0.34 | 0.15 / 21 | 1.94 | 21601 | 2733552 |
| `20261128_172902_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.678 | 31.1 | 0.46 | 0.12 / 16 | 1.96 | 21601 | 2733552 |
| `20261128_173853_baseline_capture_a7510d` | baseline | capture | sala_hugo, academy_3 | movement | 4.0 | - | - | - | 0.5 | fixed 0.7 (0.7) | 0.619 | 33.1 | 0.346 | - | 2.14 | - | - |
| `20261128_185617_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.628 | 24.8 | 0.453 | 0.14 / 8.5 | 1.84 | 21601 | 2733552 |
| `20261128_190629_baseline_capture_a7510d` | baseline | capture | sala_hugo, academy_3 | movement | 4.0 | - | - | - | 0.5 | fixed 0.7 (0.7) | 0.619 | 31.9 | 0.34 | - | 2.32 | - | - |
| `20261128_192911_cnn_gru_capture_935aad` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.517 | 23.1 | 0.285 | 0.17 / 13 | 2.11 | 21601 | 2733552 |
| `20261128_193627_cnn_gru_capture_2651c9` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.604 | 16.7 | 0.645 | 0.072 / 12 | 1.72 | 21601 | 2733552 |
| `20261128_194723_baseline_capture_935aad` | baseline | capture | sala_hugo | movement | 4.0 | - | - | - | 0.5 | fixed 0.7 (0.7) | 0.55 | 27 | 0.222 | - | 2.51 | - | - |
| `20261128_200608_baseline_capture_2651c9` | baseline | capture | academy_3 | movement | 4.0 | - | - | - | 0.5 | fixed 0.7 (0.7) | 0.604 | 9.88 | 0.412 | - | 2.71 | - | - |
| `20261128_201622_cnn_gru_room_a7510d` | cnn_gru | room | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.0324 | 38.8 | 0.02 | 0.029 / 16 | 3.22 | 21601 | 2733552 |
| `20261128_205901_cnn_gru_self_935aad` | cnn_gru | self | sala_hugo | movement | 4.0 | 0 | off | off | 0.5 | fixed 0.8 (0.8) | 1 | 0 | 1 | - | 1.03 | 21601 | 2733552 |
| `20261128_213843_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.643 | 29.3 | 0.49 | 0.13 / 17 | 1.73 | 21601 | 2733552 |
| `20261128_214401_baseline_capture_a7510d` | baseline | capture | sala_hugo, academy_3 | movement | 4.0 | - | - | - | 0.5 | fixed 0.7 (0.7) | 0.633 | 26.3 | 0.36 | - | 2.16 | - | - |
| `20261128_221628_cnn_gru_capture_935aad` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.687 | 22.6 | 0.337 | 0.18 / 11 | 2.09 | 21601 | 2733552 |
| `20261128_222456_cnn_gru_capture_2651c9` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.653 | 18.1 | 0.7 | 0.056 / 14 | 1.7 | 21601 | 2733552 |
| `20261128_223400_baseline_capture_935aad` | baseline | capture | sala_hugo | movement | 4.0 | - | - | - | 0.5 | fixed 0.7 (0.7) | 0.551 | 21.6 | 0.235 | - | 2.28 | - | - |
| `20261128_223649_baseline_capture_2651c9` | baseline | capture | academy_3 | movement | 4.0 | - | - | - | 0.5 | fixed 0.7 (0.7) | 0.49 | 10.7 | 0.431 | - | 2.75 | - | - |
| `20261128_224227_cnn_gru_room_a7510d` | cnn_gru | room | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | off | 0.5 | fixed 0.8 (0.8) | 0.017 | 12.2 | 0.0382 | 0.0048 / 2.1 | 2.07 | 21601 | 2733552 |
| `20261129_105257_cnn_gru_capture_a69388` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | 5 (all) | off | 1.5 | fixed 0.8 (0.8) | 0.643 | 26.7 | 0.495 | 0.15 / 14 | 1.77 | 21601 | 2733552 |
| `20261129_110734_cnn_gru_capture_a69388` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | off | 1.5 | fixed 0.8 (0.8) | 0.728 | 32.1 | 0.493 | 0.1 / 16 | 1.78 | 21601 | 2733552 |
| `20261129_111126_baseline_capture_a69388` | baseline | capture | sala_hugo, academy_3 | movement | 4.0 | - | - | - | 1.5 | fixed 0.7 (0.7) | 0.714 | 27.5 | 0.366 | - | 1.71 | - | - |
| `20261129_112023_cnn_gru_capture_10121e` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | 5 (all) | off | 1.5 | fixed 0.8 (0.8) | 0.585 | 15.9 | 0.308 | 0.16 / 8 | 2.14 | 21601 | 2733552 |
| `20261129_112722_cnn_gru_capture_166bd8` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.2 | 5 (all) | off | 1.5 | fixed 0.8 (0.8) | 0.639 | 14.8 | 0.664 | 0.072 / 6.5 | 1.79 | 21601 | 2733552 |
| `20261129_113027_baseline_capture_10121e` | baseline | capture | sala_hugo | movement | 4.0 | - | - | - | 1.5 | fixed 0.7 (0.7) | 0.612 | 25.5 | 0.245 | - | 2.4 | - | - |
| `20261129_113451_baseline_capture_166bd8` | baseline | capture | academy_3 | movement | 4.0 | - | - | - | 1.5 | fixed 0.7 (0.7) | 0.469 | 13.2 | 0.455 | - | 2.7 | - | - |
| `20261129_123741_cnn_gru_capture_a1ead4` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | 2 (all) | off | 1.5 | fixed 0.8 (0.8) | 0.663 | 19.1 | 0.492 | 0.093 / 9.8 | 1.69 | 21601 | 2733552 |
| `20261129_124041_cnn_gru_capture_a1ead4` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | 2 (all) | off | 1.5 | fixed 0.8 (0.8) | 0.663 | 27.8 | 0.529 | 0.063 / 12 | 1.79 | 21601 | 2733552 |
| `20261129_143328_cnn_gru_capture_a1ead4` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | off | 1.5 | fixed 0.8 (0.8) | 0.684 | 25.8 | 0.512 | 0.11 / 12 | 1.77 | 21601 | 2733552 |
| `20261129_143709_baseline_capture_a1ead4` | baseline | capture | sala_hugo, academy_3 | movement | 4.0 | - | - | - | 1.5 | fixed 0.7 (0.7) | 0.694 | 27.1 | 0.389 | - | 1.88 | - | - |
| `20261129_144550_cnn_gru_capture_40e7c0` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | 2 (all) | off | 1.5 | fixed 0.8 (0.8) | 0.544 | 19.3 | 0.341 | 0.18 / 9 | 1.75 | 21601 | 2733552 |
| `20261129_145451_cnn_gru_capture_40e7c0` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | off | off | 1.5 | fixed 0.8 (0.8) | 0.544 | 20.3 | 0.359 | 0.21 / 16 | 1.84 | 21601 | 2733552 |
| `20261129_150315_cnn_gru_capture_dec724` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.2 | 2 (all) | off | 1.5 | fixed 0.8 (0.8) | 0.626 | 12.9 | 0.687 | 0.075 / 6.8 | 1.52 | 21601 | 2733552 |
| `20261129_151041_cnn_gru_capture_dec724` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.2 | off | off | 1.5 | fixed 0.8 (0.8) | 0.66 | 13.5 | 0.689 | 0.084 / 5.8 | 1.44 | 21601 | 2733552 |
| `20261129_151249_baseline_capture_40e7c0` | baseline | capture | sala_hugo | movement | 4.0 | - | - | - | 1.5 | fixed 0.7 (0.7) | 0.612 | 23.1 | 0.28 | - | 1.95 | - | - |
| `20261129_151437_baseline_capture_dec724` | baseline | capture | academy_3 | movement | 4.0 | - | - | - | 1.5 | fixed 0.7 (0.7) | 0.51 | 11.5 | 0.451 | - | 2.8 | - | - |
| `20261129_172742_cnn_gru_capture_a1ead4` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | 2 (no falls) | 2 | 1.5 | fixed 0.8 (0.8) | 0.602 | 12.7 | 0.558 | 0.081 / 4.7 | 1.57 | 21601 | 2733552 |
| `20261129_174311_cnn_gru_capture_a1ead4` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | off | 2 | 1.5 | fixed 0.8 (0.8) | 0.704 | 18.7 | 0.555 | 0.1 / 3.7 | 1.62 | 21601 | 2733552 |
| `20261129_175610_cnn_gru_capture_a1ead4` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | 2 (no falls) | off | 1.5 | fixed 0.8 (0.8) | 0.694 | 20.7 | 0.502 | 0.08 / 11 | 1.99 | 21601 | 2733552 |
| `20261129_175932_baseline_capture_a1ead4` | baseline | capture | sala_hugo, academy_3 | movement | 4.0 | - | - | - | 1.5 | fixed 0.7 (0.7) | 0.694 | 27.1 | 0.389 | - | 1.88 | - | - |
| `20261129_180830_cnn_gru_capture_40e7c0` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | 2 (no falls) | 2 | 1.5 | fixed 0.8 (0.8) | 0.551 | 11.6 | 0.393 | 0.093 / 5.1 | 1.86 | 21601 | 2733552 |
| `20261129_181724_cnn_gru_capture_40e7c0` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | off | 2 | 1.5 | fixed 0.8 (0.8) | 0.592 | 14.1 | 0.41 | 0.15 / 6.1 | 1.77 | 21601 | 2733552 |
| `20261129_182621_cnn_gru_capture_dec724` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.2 | 2 (no falls) | 2 | 1.5 | fixed 0.8 (0.8) | 0.646 | 10.4 | 0.737 | 0.045 / 5 | 1.52 | 21601 | 2733552 |
| `20261129_183411_cnn_gru_capture_dec724` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.2 | off | 2 | 1.5 | fixed 0.8 (0.8) | 0.639 | 11.8 | 0.709 | 0.094 / 2.1 | 1.59 | 21601 | 2733552 |
| `20261129_183619_baseline_capture_40e7c0` | baseline | capture | sala_hugo | movement | 4.0 | - | - | - | 1.5 | fixed 0.7 (0.7) | 0.612 | 23.1 | 0.28 | - | 1.95 | - | - |
| `20261129_183803_baseline_capture_dec724` | baseline | capture | academy_3 | movement | 4.0 | - | - | - | 1.5 | fixed 0.7 (0.7) | 0.51 | 11.5 | 0.451 | - | 2.8 | - | - |
| `20261129_233947_cnn_gru_capture_a1ead4` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | 2 (no falls) | 2 | 1.5 | fixed 0.8 (0.8) | 0.656 | 12.9 | 0.568 | 0.054 / 5.1 | 1.61 | 21601 | 2733552 |
| `20261129_233947_cnn_gru_capture_a1ead4` | cnn_gru (distilled) | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | 2 (no falls) | 2 | 1.5 | fixed 0.8 (0.8) | 0.527 | 6.77 | 0.611 | 0.092 / 2.1 | 1.63 | 21601 | 2733552 |
