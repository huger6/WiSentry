from array import array
import struct

import pytest

from ml_pipeline.data_collection.serial_collector import (
    _capture_sampling_metadata,
    _update_csi_baseline,
)
from ml_pipeline.preprocessing.sampling import gap_threshold_us
from ml_pipeline.data_collection.protocol import FrameDecoder, csi_fields, encode_frame


def test_timestamp_jump_resets_sequence_and_counter_baselines():
    threshold = gap_threshold_us(10_000, 5)
    frames = []
    for seq, timestamp in [(100, 1_000_000), (8_620, 48_150_000), (8_621, 48_160_000)]:
        payload = struct.pack('<IQBbH', seq, timestamp, 1, -40, 2) + b'\x01\x02'
        frames.append(encode_frame(1, payload))
    decoder = FrameDecoder()
    decoded = decoder.feed(b''.join(frames))
    previous_seq, previous_counters, previous_timestamp = 100, [4, 5], None
    sequence_gaps = 0
    timestamp_jumps = []
    for row, frame in enumerate(decoded, start=1):
        seq, stamp, *_ = csi_fields(frame.payload)
        previous_seq, previous_counters, missing, jump = _update_csi_baseline(
            previous_seq, previous_counters, previous_timestamp, seq, stamp, threshold, row=row
        )
        sequence_gaps += missing
        if jump:
            timestamp_jumps.append(jump)
        previous_timestamp = stamp
    assert sequence_gaps == 0
    assert timestamp_jumps == [{
        'before_us': 1_000_000, 'after_us': 48_150_000,
        'duration_s': 47.15, 'row': 2, 'seq_missing': 8_519,
    }]
    assert previous_seq == 8_621
    assert previous_counters is None


def test_collector_sampling_metadata_uses_longest_segment():
    times = array('Q', [i * 10_000 for i in range(10)] +
                  [47_230_000 + i * 10_000 for i in range(994)])
    fs, segment = _capture_sampling_metadata(times)
    assert fs == pytest.approx(100)
    assert segment['rows'] == 994
    assert segment['duration_s'] == pytest.approx(9.93)
    assert segment['start_timestamp_us'] == 47_230_000
