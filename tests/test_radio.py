"""Free-space geometry of the Wi-Fi link (ml_pipeline/shared/radio.py)."""
import numpy as np
import pytest

from ml_pipeline.shared import radio

EMITTER, RECEIVER = (0.0, 0.0, 1.0), (4.0, 0.0, 1.0)     # 4 m apart, 1 m above the floor


def test_channel_frequency_and_wavelength():
    assert radio.frequency(1) == 2412e6
    assert radio.frequency(14) == 2484e6
    assert radio.frequency(36) == 5180e6
    assert radio.wavelength(36) == pytest.approx(0.0579, abs=1e-4)
    for channel in (0, 15, 200):
        with pytest.raises(ValueError, match="not a 2.4 or 5 GHz"):
            radio.frequency(channel)


def test_reflection_is_0_db_halfway_stronger_near_a_board_and_weaker_away_from_the_link():
    halfway, near_emitter, away = radio.reflection_db(EMITTER, RECEIVER, [(2, 0, 1), (0.5, 0, 1), (2, 3, 1)])
    assert halfway == pytest.approx(0, abs=1e-9)
    assert near_emitter > 0 > away
    # On a board the distance is held at 5 cm instead of reaching zero.
    assert np.isfinite(radio.reflection_db(EMITTER, RECEIVER, [EMITTER])).all()


def test_first_fresnel_zone_reaches_about_24_cm_from_the_middle_of_a_4_m_link():
    length = radio.wavelength(36)       # Radius halfway: sqrt(length * 2 m * 2 m / 4 m) = 0.24 m
    zones = radio.fresnel_zone(EMITTER, RECEIVER, [(2, 0, 1), (2, 0.2, 1), (2, 0.3, 1), (2, 1, 1)], length)
    assert list(zones[:3]) == [1, 1, 2]
    assert zones[3] > 10


def test_a_standing_person_on_the_link_reaches_the_first_zone_unless_the_link_passes_over_the_head():
    floor = np.array([[2.0, 0.0], [2.0, 1.5]])
    length = radio.wavelength(36)
    assert list(radio.person_in_first_zone(EMITTER, RECEIVER, floor, length)) == [True, False]
    high = (0.0, 0.0, 2.5), (4.0, 0.0, 2.5)
    assert not radio.person_in_first_zone(*high, floor, length).any()


def test_a_person_is_a_power_mean_over_the_body_heights():
    floor = np.zeros((3, 4, 2)) + [2.0, 0.0]         # Any shape of floor points, the last axis (x, y).
    gains = radio.person_reflection_db(EMITTER, RECEIVER, floor)
    assert gains.shape == (3, 4)
    one_height = radio.person_reflection_db(EMITTER, RECEIVER, floor[:1, :1], heights=[1.0])
    assert one_height[0, 0] == pytest.approx(0, abs=1e-9)
    # The other heights are further from both boards, so the whole body reflects less than its middle.
    assert gains[0, 0] < 0
