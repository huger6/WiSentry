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
    for folder in ('detector', 'detector_ble'):
        assert '../components"' in (ROOT / 'firmware' / folder / 'CMakeLists.txt').read_text()
    assert '../components/csi_receiver"' in collector


def test_every_detector_uses_the_same_partitions():
    # A board can switch between them without losing its configuration or its model.
    def table(folder):
        lines = (ROOT / 'firmware' / folder / 'partitions.csv').read_text().splitlines()
        return [line for line in lines if line.strip() and not line.startswith('#')]

    tables = [table(folder) for folder in DETECTORS]
    assert all(rows == tables[0] for rows in tables)


@pytest.mark.parametrize('config', ('sdkconfig', 'sdkconfig.defaults'))
@pytest.mark.parametrize('line', ['CONFIG_IDF_TARGET="esp32c5"', 'CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y',
                                  'CONFIG_BT_NIMBLE_ENABLED=y', 'CONFIG_BT_NIMBLE_ATT_PREFERRED_MTU=517',
                                  'CONFIG_BT_NIMBLE_HOST_TASK_STACK_SIZE=8192',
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
    assert listed == {path.relative_to(main).as_posix() for path in main.rglob('*.c')}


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


def test_offline_detector_captures_like_the_detector():
    # Its captures must be comparable with the detector's: same capture, ping, USB and model settings.
    prefixes = ('CONFIG_CSI_', 'CONFIG_PING_', 'CONFIG_WIFI_', 'CONFIG_TELEMETRY_', 'CONFIG_WISENTRY_INFERENCE',
                'CONFIG_WISENTRY_USB_COLLECTOR', 'CONFIG_ESP_WIFI_CSI_ENABLED')

    def capture_settings(folder):
        lines = (ROOT / 'firmware' / folder / 'sdkconfig').read_text().splitlines()
        return [line for line in lines if line.lstrip('# ').startswith(prefixes)]

    assert sorted(capture_settings('detector_offline')) == sorted(capture_settings('detector'))


def test_offline_detector_uses_its_own_copy_of_the_components():
    # It is a frozen copy of commit 5952499: firmware/components must not reach it.
    project = ROOT / 'firmware/detector_offline'
    assert 'set(EXTRA_COMPONENT_DIRS' not in (project / 'CMakeLists.txt').read_text()
    for component in ('csi_receiver', 'fall_inference'):
        assert (project / 'components' / component / 'CMakeLists.txt').is_file()


def _setting(folder, config, name):
    match = re.search(rf'^CONFIG_{name}="([^"]*)"$', (ROOT / 'firmware' / folder / config).read_text(), re.MULTILINE)
    return match.group(1) if match else None


@pytest.mark.parametrize('config', ('sdkconfig', 'sdkconfig.defaults'))
def test_every_receiver_joins_the_emitters_network(config):
    # The receiver pings the emitter's SoftAP; the CSI comes from its replies.
    for emitter in ('emitter', 'emitter_offline'):
        assert _setting(emitter, 'sdkconfig', 'EMITTER_WIFI_SSID') == 'WiSentry-Emitter'
        assert _setting(emitter, 'sdkconfig', 'EMITTER_WIFI_PASSWORD') == 'wisentry-csi'
    for receiver in RECEIVERS:
        assert _setting(receiver, config, 'WIFI_SSID') == 'WiSentry-Emitter', receiver
        assert _setting(receiver, config, 'WIFI_PASSWORD') == 'wisentry-csi', receiver


def test_router_mode_upstream_is_not_the_emitters_own_network():
    # A hotspot named like the emitter would take the receiver away from the emitter.
    upstream = _setting('emitter', 'sdkconfig', 'EMITTER_UPLINK_SSID')
    assert upstream and upstream != _setting('emitter', 'sdkconfig', 'EMITTER_WIFI_SSID')
