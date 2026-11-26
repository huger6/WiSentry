# Diagrams

PlantUML diagrams of the project's main flows. Each one names the source file it
describes; update the diagram when that code changes.

| Diagram | Type | What it shows |
|---|---|---|
| [01_project_workflow](./01_project_workflow.plantuml) | Activity (swimlanes) | End to end: flashing both boards, collecting labeled captures, training, promoting a model. |
| [02_receiver_startup](./02_receiver_startup.plantuml) | Activity | Receiver boot (`firmware/collector/main/main.c`): NVS, telemetry and host-session tasks, Wi-Fi, CSI capture, traffic generator. |
| [03_csi_callback](./03_csi_callback.plantuml) | Decision tree | Filters and counters applied to every CSI frame (`tasks/csi_capture.c`). |
| [04_telemetry_task](./04_telemetry_task.plantuml) | Activity | Telemetry loop (`tasks/telemetry.c`): commands, CSI frames, STAT, watchdog and Wi-Fi checks. |
| [05_session_commands](./05_session_commands.plantuml) | Decision tree | How START, HEARTBEAT and STOP are handled, including every START_ACK status. |
| [06_session_states](./06_session_states.plantuml) | State machine | IDLE / RUNNING transitions (`session_fsm.c`). |
| [07_collector_capture](./07_collector_capture.plantuml) | Activity | One capture with `serial_collector.py`: handshake, frame loop, reconnects, final metadata. |
| [08_training_dataset_build](./08_training_dataset_build.plantuml) | Activity | Training cache (`training/dataset.py`): parse once, global mask, per-capture processing, exclusions. |
| [09_window_labeling](./09_window_labeling.plantuml) | Decision tree | Label of one window: positive, ignored, negative, hard negative. |
| [10_training_run](./10_training_run.plantuml) | Activity | One training run (`training/train.py`): folds, fitting, threshold, final model, model card. |
| [11_alarms_and_metrics](./11_alarms_and_metrics.plantuml) | Activity | From window probabilities to alarms, matched falls, severity and metrics (`training/evaluate.py`). |

## Viewing and exporting

- **VS Code:** with the PlantUML extension (`jebbs.plantuml`), open a file and press
  `Alt+D` to preview; use "PlantUML: Export Current Diagram" for PNG or SVG.
- **Command line** (Java required; the extension ships `plantuml.jar`):

  ```powershell
  java -jar "$env:USERPROFILE\.vscode\extensions\jebbs.plantuml-2.18.1\plantuml.jar" -tsvg docs\diagrams\*.plantuml
  ```

The activity diagrams render without Graphviz. The state diagram uses
`!pragma layout smetana`, so it does not need Graphviz either.
