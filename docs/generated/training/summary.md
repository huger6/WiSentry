# Training run comparison

Threshold: how each run chose it (target validation recall, or fixed), and the final model's value. Time stretch: the training augmentation range (±), networks only.

| Run | Model | Split | Rooms | Band | Window (s) | Time stretch | Threshold | Fall recall | FA/h | Window AP | Latency (s) | Params | MACs/window |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `20261122_175508_baseline_capture_6957fa` | baseline | capture | all | movement | 4.0 | - | recall 0.95 (0.512) | 0.646 | 140 | 0.306 | 2.48 | - | - |
| `20261122_191737_cnn_gru_capture_6957fa` | cnn_gru | capture | all | movement | 4.0 | 0 | recall 0.95 (0.0433) | 0.552 | 153 | 0.221 | 2.46 | 21601 | 2733552 |
| `20261127_163729_cnn_gru_capture_935aad` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0 | recall 0.95 (0.0968) | 0.506 | 126 | 0.0992 | 1.48 | 21601 | 2733552 |
| `20261127_180919_cnn_gru_room_a7510d` | cnn_gru | room | sala_hugo, academy_3 | movement | 4.0 | 0 | recall 0.95 (0.0368) | 0.18 | 102 | 0.0258 | 2.59 | 21601 | 2733552 |
| `20261127_193307_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0 | recall 0.95 (0.0422) | 0.472 | 166 | 0.242 | 1.65 | 21601 | 2733552 |
| `20261127_194013_cnn_gru_capture_2651c9` | cnn_gru | capture | academy_3 | movement | 4.0 | 0 | recall 0.95 (0.924) | 0.597 | 107 | 0.533 | 2.01 | 21601 | 2733552 |
| `20261127_194504_baseline_capture_6957fa` | baseline | capture | all | movement | 4.0 | - | recall 0.95 (0.302) | 0.602 | 64.5 | 0.247 | 2.4 | - | - |
| `20261127_214816_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.1 | fixed 0.7 (0.7) | 0.51 | 41.6 | 0.364 | 1.75 | 21601 | 2733552 |
| `20261127_220536_cnn_gru_capture_9d96e0` | cnn_gru | capture | sala_hugo, academy_3 | wideband | 4.0 | 0 | fixed 0.7 (0.7) | 0.28 | 27.2 | 0.206 | 1.49 | 21601 | 2733552 |
| `20261127_222835_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.531 | 21.9 | 0.357 | 2 | 21601 | 2733552 |
| `20261127_223734_cnn_gru_room_6957fa` | cnn_gru | room | all | movement | 4.0 | 0.1 | fixed 0.8 (0.8) | 0.0737 | 49.8 | 0.0256 | 2.91 | 21601 | 2733552 |
| `20261127_224504_cnn_gru_capture_2651c9` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.1 | fixed 0.8 (0.8) | 0.572 | 22 | 0.576 | 1.59 | 21601 | 2733552 |
| `20261128_005546_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.572 | 27.4 | 0.36 | 1.86 | 21601 | 2733552 |
| `20261128_155916_cnn_gru_capture_935aad` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.639 | 29.8 | 0.34 | 1.94 | 21601 | 2733552 |
| `20261128_172902_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.678 | 31.1 | 0.46 | 1.96 | 21601 | 2733552 |
| `20261128_173853_baseline_capture_a7510d` | baseline | capture | sala_hugo, academy_3 | movement | 4.0 | - | fixed 0.7 (0.7) | 0.619 | 33.1 | 0.346 | 2.14 | - | - |
| `20261128_185617_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.628 | 24.8 | 0.453 | 1.84 | 21601 | 2733552 |
| `20261128_190629_baseline_capture_a7510d` | baseline | capture | sala_hugo, academy_3 | movement | 4.0 | - | fixed 0.7 (0.7) | 0.619 | 31.9 | 0.34 | 2.32 | - | - |
| `20261128_192911_cnn_gru_capture_935aad` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.517 | 23.1 | 0.285 | 2.11 | 21601 | 2733552 |
| `20261128_193627_cnn_gru_capture_2651c9` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.604 | 16.7 | 0.645 | 1.72 | 21601 | 2733552 |
| `20261128_194723_baseline_capture_935aad` | baseline | capture | sala_hugo | movement | 4.0 | - | fixed 0.7 (0.7) | 0.55 | 27 | 0.222 | 2.51 | - | - |
| `20261128_200608_baseline_capture_2651c9` | baseline | capture | academy_3 | movement | 4.0 | - | fixed 0.7 (0.7) | 0.604 | 9.88 | 0.412 | 2.71 | - | - |
| `20261128_201622_cnn_gru_room_a7510d` | cnn_gru | room | sala_hugo, academy_3 | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.0324 | 38.8 | 0.02 | 3.22 | 21601 | 2733552 |
| `20261128_205901_cnn_gru_self_935aad` | cnn_gru | self | sala_hugo | movement | 4.0 | 0 | fixed 0.8 (0.8) | 1 | 0 | 1 | 1.03 | 21601 | 2733552 |
| `20261128_213843_cnn_gru_capture_a7510d` | cnn_gru | capture | sala_hugo, academy_3 | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.643 | 29.3 | 0.49 | 1.73 | 21601 | 2733552 |
| `20261128_214401_baseline_capture_a7510d` | baseline | capture | sala_hugo, academy_3 | movement | 4.0 | - | fixed 0.7 (0.7) | 0.633 | 26.3 | 0.36 | 2.16 | - | - |
| `20261128_221628_cnn_gru_capture_935aad` | cnn_gru | capture | sala_hugo | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.687 | 22.6 | 0.337 | 2.09 | 21601 | 2733552 |
| `20261128_222456_cnn_gru_capture_2651c9` | cnn_gru | capture | academy_3 | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.653 | 18.1 | 0.7 | 1.7 | 21601 | 2733552 |
| `20261128_223400_baseline_capture_935aad` | baseline | capture | sala_hugo | movement | 4.0 | - | fixed 0.7 (0.7) | 0.551 | 21.6 | 0.235 | 2.28 | - | - |
| `20261128_223649_baseline_capture_2651c9` | baseline | capture | academy_3 | movement | 4.0 | - | fixed 0.7 (0.7) | 0.49 | 10.7 | 0.431 | 2.75 | - | - |
| `20261128_224227_cnn_gru_room_a7510d` | cnn_gru | room | sala_hugo, academy_3 | movement | 4.0 | 0.2 | fixed 0.8 (0.8) | 0.017 | 12.2 | 0.0382 | 2.07 | 21601 | 2733552 |
