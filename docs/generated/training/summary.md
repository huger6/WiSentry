# Training run comparison

| Run | Model | Split | Band | Window (s) | Fall recall | FA/h | Window AP | Latency (s) | Params | MACs/window |
|---|---|---|---|---|---|---|---|---|---|---|
| `20261122_175508_baseline_capture_6957fa` | baseline | capture | movement | 4.0 | 0.646 | 140 | 0.306 | 2.48 | - | - |
| `20261122_191737_cnn_gru_capture_6957fa` | cnn_gru | capture | movement | 4.0 | 0.552 | 153 | 0.221 | 2.46 | 21601 | 2733552 |
