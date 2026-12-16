"""What the paper's figures are drawn from: its training runs, its alarm threshold and the names of the rooms.

tools/plot_paper_figures.py, tools/plot_results_figures.py and tools/plot_room_maps.py read these. After
training new runs on new captures, name them here and draw the figures again.
"""
from __future__ import annotations

import re
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
FIGURE_DIR = PROJECT_DIR / "docs" / "paper" / "figures"

THRESHOLD = 0.7         # Alarm threshold of the deployed model, used for every result at one threshold.

# Runs, by the name of their report in docs/generated/training (and of their folder in models/runs).
FINAL_RUN = "20261212_182902_cnn_gru_capture_f0ad3c"         # 5 folds by capture x 5 seeds, with students.
BASELINE_RUN = "20261213_011554_baseline_capture_f0ad3c"     # Feature baseline, same captures and folds.

# Generalization: single networks trained with the earlier recipe (gain sigma 0.2, 5 % noise, patience 10).
ALL_ROOMS_RUN = "20261213_010823_cnn_gru_capture_f0ad3c"     # All four rooms, 5 folds by capture.
ROOM_LEFT_OUT_RUN = "20261211_214448_cnn_gru_room_f0ad3c"    # Leave-one-room-out, on the first 714 captures.
ONE_ROOM_RUNS = {                                            # One room only, 5 folds by capture.
    "room_hugo": "20261213_013140_cnn_gru_capture_40e7c0",
    "academy_3": "20261213_014104_cnn_gru_capture_dec724",
    "kitchen_mateus": "20261213_014952_cnn_gru_capture_65c5a6",
    "room_rodrigo": "20261213_015726_cnn_gru_capture_833fde",
}

# Names of the rooms in the paper, in the order its tables use.
ROOM_NAMES = {
    "room_hugo": "Living room A",
    "room_rodrigo": "Living room B",
    "kitchen_mateus": "Kitchen",
    "academy_3": "Classroom",
}

# Names of the labels of dataset/labels.md in the paper.
LABEL_NAMES = {
    "fall_forward": "Forward", "fall_backward": "Backward", "fall_side_left": "Side, left",
    "fall_side_right": "Side, right", "fall_recovered": "Recovered",
    "stumble_recovered": "Stumble", "sit_abrupt": "Sitting down abruptly", "lie_down_fast": "Lying down fast",
    "bend_pickup": "Bending to pick up", "crouch_kneel": "Crouching or kneeling", "stand_up_fast": "Standing up fast",
    "drop_object": "Dropped object", "door_slam": "Door slam", "door_pass": "Walking through a door",
    "jump_stomp_clap": "Jump, stomp or clap",
    "empty_room": "Empty room", "empty_adjacent_activity": "Activity next door", "standing": "Standing",
    "walking": "Walking", "sitting": "Sitting", "sedentary_activity": "Sedentary activity", "lying": "Lying",
    "chores": "Chores", "vigorous": "Vigorous exercise", "pet": "Cat alone", "interference": "Interference",
    "random": "Unscripted activity",
}


def room_name(room: str) -> str:
    """The room's name in the paper. A room not named above keeps its own name, with spaces."""
    return ROOM_NAMES.get(room) or room.replace("_", " ").capitalize()


def label_name(label: str) -> str:
    """The label's name in the paper. A label not named above keeps its own name, with spaces."""
    return LABEL_NAMES.get(label) or label.replace("_", " ").capitalize()


def room_order(rooms) -> list[str]:
    """Rooms in the paper's order, then any other room by name."""
    known = [room for room in ROOM_NAMES if room in rooms]
    return known + sorted(set(rooms) - set(known))


def file_name(room: str) -> str:
    """The room's paper name as a file name: 'Living room A' becomes 'living_room_a'."""
    return re.sub(r"[^a-z0-9]+", "_", room_name(room).lower()).strip("_")
