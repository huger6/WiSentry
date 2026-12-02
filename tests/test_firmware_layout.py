"""The firmware/<project> layout that serial_collector.py relies on.

The receiver sends "<project name>/<version>" as its firmware ID. The collector maps that
name back to firmware/<folder>/sdkconfig, so each project must be called wisentry_<folder>.
"""
from pathlib import Path
import re

import pytest

from ml_pipeline.data_collection.serial_collector import (DATASET_FIRMWARE, FIRMWARE_DIR,
                                                          _declared_config, firmware_project)

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ('collector', 'detector', 'emitter')
RECEIVERS = ('collector', 'detector')


@pytest.mark.parametrize('folder', PROJECTS)
def test_project_name_matches_its_folder(folder):
    cmake = (ROOT / 'firmware' / folder / 'CMakeLists.txt').read_text()
    assert re.search(rf'^project\(wisentry_{folder}\)$', cmake, re.MULTILINE)


@pytest.mark.parametrize('folder', RECEIVERS)
def test_receiver_sdkconfig_has_the_declared_values(folder):
    declared = _declared_config(ROOT / 'firmware' / folder / 'sdkconfig')
    assert declared['expected_csi_sampling_hz'] == 1000 / declared['ping_interval_ms']


@pytest.mark.parametrize('folder', RECEIVERS)
@pytest.mark.parametrize('config', ('sdkconfig', 'sdkconfig.defaults'))
def test_receiver_config_enables_wifi_csi(folder, config):
    # ESP-IDF leaves CSI off by default. A sdkconfig regenerated from incomplete defaults
    # (idf.py set-target) made esp_wifi_set_csi_config fail at boot on 2026-11-26.
    text = (ROOT / 'firmware' / folder / config).read_text()
    assert re.search(r'^CONFIG_ESP_WIFI_CSI_ENABLED=y$', text, re.MULTILINE)


def test_collector_defaults_to_the_dataset_firmware():
    assert FIRMWARE_DIR == ROOT / 'firmware'
    assert (FIRMWARE_DIR / DATASET_FIRMWARE / 'sdkconfig').is_file()


def test_detector_reaches_the_shared_components_and_collector_only_the_receiver():
    detector = (ROOT / 'firmware/detector/CMakeLists.txt').read_text()
    collector = (ROOT / 'firmware/collector/CMakeLists.txt').read_text()
    assert '../components"' in detector
    assert '../components/csi_receiver"' in collector


@pytest.mark.parametrize('firmware_id, project', [
    ('wisentry_collector/7551e61-dirty', 'collector'),
    ('wisentry_detector/v0.2-3-gabc1234', 'detector'),
    ('9cb2007', None),          # builds from before the firmware/<project> layout
    ('unknown', None),
    (None, None),
])
def test_firmware_project_reads_the_project_from_the_id(firmware_id, project):
    assert firmware_project(firmware_id) == project
