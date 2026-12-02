"""Host tests for the three-byte LoRaWAN application payload."""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
from pathlib import Path

import pytest

import c_build

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "firmware" / "components" / "lora_comms" / "lora_payload.cpp"


@pytest.fixture(scope="module")
def payload_library(tmp_path_factory):
    directory = tmp_path_factory.mktemp("lora_payload")
    library = directory / ("lora_payload.dll" if os.name == "nt" else "lora_payload.so")
    definition = directory / "lora_payload.def"
    definition.write_text(
        "EXPORTS\n    lora_payload_encode\n    lora_payload_confidence_percent\n",
        encoding="ascii",
    )

    compiler = next((shutil.which(name) for name in ("g++", "clang++") if shutil.which(name)), None)
    if compiler:
        command = [compiler, "-shared", "-O2", "-std=c++11", "-o", str(library), str(SOURCE)]
        if os.name == "nt":
            machine = subprocess.run([compiler, "-dumpmachine"], capture_output=True, text=True)
            command += [f"-Wl,/DEF:{definition}"] if "msvc" in machine.stdout else [str(definition)]
        else:
            command += ["-fPIC"]
        result = subprocess.run(command, capture_output=True, text=True)
    else:
        toolchain = c_build.toolchain()
        if toolchain is None or toolchain[0] != "msvc":
            pytest.skip("no C++ compiler available for LoRa payload test")
        tool = toolchain[1]
        command = [
            tool["cl"], "/nologo", "/O2", "/std:c++14", "/EHsc", "/LD", str(SOURCE),
            f"/Fe{library}", "/link", f"/DEF:{definition}",
        ]
        result = subprocess.run(command, capture_output=True, text=True, env=tool["env"], cwd=directory)

    assert result.returncode == 0, f"C++ build failed:\n{result.stdout}\n{result.stderr}"
    library = ctypes.CDLL(str(library))
    library.lora_payload_encode.argtypes = [
        ctypes.c_uint8, ctypes.c_int, ctypes.c_uint8, ctypes.POINTER(ctypes.c_uint8),
    ]
    library.lora_payload_confidence_percent.argtypes = [ctypes.c_float]
    library.lora_payload_confidence_percent.restype = ctypes.c_uint8
    return library


@pytest.mark.parametrize(
    ("room_id", "event_type", "confidence", "expected"),
    [
        (1, 0, 100, [0x01, 0x00, 0x64]),
        (1, 1, 0x5F, [0x01, 0x01, 0x5F]),
        (255, 1, 255, [0xFF, 0x01, 100]),
    ],
)
def test_payload_encoding_is_three_bytes(payload_library, room_id, event_type, confidence, expected):
    output = (ctypes.c_uint8 * 3)()
    payload_library.lora_payload_encode(room_id, event_type, confidence, output)
    assert list(output) == expected


@pytest.mark.parametrize(
    ("probability", "expected"),
    [(0.0, 0), (-0.1, 0), (0.945, 95), (0.995, 100), (1.0, 100)],
)
def test_probability_is_rounded_and_clamped_to_percent(payload_library, probability, expected):
    assert payload_library.lora_payload_confidence_percent(probability) == expected
