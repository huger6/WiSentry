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
PROJECTS = ('collector', 'detector', 'detector_ble', 'detector_offline', 'emitter', 'emitter_offline')
RECEIVERS = ('collector', 'detector', 'detector_ble', 'detector_offline')
DETECTORS = ('detector', 'detector_ble', 'detector_offline')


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


def test_detectors_reach_the_shared_components_and_collector_only_the_receiver():
    collector = (ROOT / 'firmware/collector/CMakeLists.txt').read_text()
    for folder in DETECTORS:
        assert '../components"' in (ROOT / 'firmware' / folder / 'CMakeLists.txt').read_text()
    assert '../components/csi_receiver"' in collector


def test_every_detector_uses_the_same_partitions():
    # A board can switch between them without losing its configuration or its model.
    tables = [(ROOT / 'firmware' / folder / 'partitions.csv').read_text() for folder in DETECTORS]
    assert all(table == tables[0] for table in tables)


@pytest.mark.parametrize('config', ('sdkconfig', 'sdkconfig.defaults'))
@pytest.mark.parametrize('line', ['CONFIG_IDF_TARGET="esp32c5"', 'CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y',
                                  'CONFIG_BT_NIMBLE_ENABLED=y', 'CONFIG_BT_NIMBLE_ATT_PREFERRED_MTU=517',
                                  'CONFIG_BT_NIMBLE_HOST_TASK_STACK_SIZE=8192', 'CONFIG_WIFI_SSID=""',
                                  'CONFIG_ESP_PROTOCOMM_SUPPORT_SECURITY_VERSION_1=y',
                                  'CONFIG_PARTITION_TABLE_CUSTOM=y'])
def test_detector_ble_settings_that_setup_depends_on(config, line):
    lines = (ROOT / 'firmware/detector_ble' / config).read_text().splitlines()
    assert line in lines
    # idf.py may reset a value that its "# default:" mark says nobody chose.
    assert lines[lines.index(line) - 1] != '# default:' or line == 'CONFIG_IDF_TARGET="esp32c5"'


@pytest.mark.parametrize('folder', DETECTORS)
def test_every_source_listed_in_cmake_exists(folder):
    main = ROOT / 'firmware' / folder / 'main'
    listed = set(re.findall(r'"([\w/]+\.c)"', (main / 'CMakeLists.txt').read_text()))
    assert listed == {path.name for path in main.glob('*.c')}


@pytest.mark.parametrize('component', ('csi_receiver', 'detector_app', 'fall_inference', 'provisioning'))
def test_every_component_source_exists_and_is_listed(component):
    folder = ROOT / 'firmware/components' / component
    listed = set(re.findall(r'"([\w/]+\.c)"', (folder / 'CMakeLists.txt').read_text()))
    assert listed == {path.relative_to(folder).as_posix() for path in folder.rglob('*.c')}


@pytest.mark.parametrize('firmware_id, project', [
    ('wisentry_detector_ble/7551e61', 'detector_ble'),
    ('wisentry_collector/7551e61-dirty', 'collector'),
    ('wisentry_detector/v0.2-3-gabc1234', 'detector'),
    ('9cb2007', None),          # builds from before the firmware/<project> layout
    ('unknown', None),
    (None, None),
])
def test_firmware_project_reads_the_project_from_the_id(firmware_id, project):
    assert firmware_project(firmware_id) == project


def test_offline_detector_has_no_backend_and_ignores_the_stored_configuration():
    # It records where the emitter has no Internet: no uplink, and always the emitter set in
    # menuconfig, whatever a setup left in NVS.
    code = re.sub(r'//.*', '', (ROOT / 'firmware/detector_offline/main/main.c').read_text())
    assert 'uplink_' not in code and 'config_store_' not in code
    assert 'wifi_connection_start(CONFIG_WIFI_SSID, CONFIG_WIFI_PASSWORD,' in code


def test_offline_detector_captures_like_the_detector():
    # Its captures must be comparable with the detector's: same capture, ping, USB and model settings.
    prefixes = ('CONFIG_CSI_', 'CONFIG_PING_', 'CONFIG_WIFI_', 'CONFIG_TELEMETRY_', 'CONFIG_WISENTRY_INFERENCE',
                'CONFIG_WISENTRY_USB_COLLECTOR', 'CONFIG_ESP_WIFI_CSI_ENABLED')

    def capture_settings(folder):
        lines = (ROOT / 'firmware' / folder / 'sdkconfig').read_text().splitlines()
        return [line for line in lines if line.lstrip('# ').startswith(prefixes)]

    assert capture_settings('detector_offline') == capture_settings('detector')
